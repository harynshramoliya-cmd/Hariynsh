import os
import io
import math
import random
import aiohttp
import discord
from discord.ext import commands
from aiohttp import web
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# --- CONFIGURATION ---
TOKEN = os.environ.get("DISCORD_TOKEN")
WELCOME_CHANNEL_NAME = "welcome"  # Change if your channel has emojis/different name
RULES_CHANNEL_NAME = "rules"
ROLES_CHANNEL_NAME = "self-roles"

# --- BOT SETUP ---
intents = discord.Intents.default()
intents.members = True          # Required to detect new joins
intents.message_content = True  # Required for commands

bot = commands.Bot(command_prefix="!", intents=intents)

# --- RENDER KEEP-ALIVE WEB SERVER ---
async def health_check(request):
    return web.Response(text="Bot is online and running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

# --- IMAGE & ANIMATION HELPERS ---
async def fetch_avatar(session, url, size):
    """Downloads an avatar/icon and crops it into a clean circle."""
    if not url:
        img = Image.new("RGBA", (size, size), (45, 50, 75, 255))
    else:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.read()
                img = Image.open(io.BytesIO(data)).convert("RGBA")
            else:
                img = Image.new("RGBA", (size, size), (45, 50, 75, 255))

    img = img.resize((size, size), Image.Resampling.LANCZOS)

    # Create circular mask
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)

    output = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    output.paste(img, (0, 0), mask=mask)
    return output

def load_font(size, bold=False):
    """Loads a clean system font with a safe fallback for Linux/Render containers."""
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

async def create_animated_welcome_board(member: discord.Member, guild: discord.Guild) -> io.BytesIO:
    """Generates a 20-frame animated GIF welcome card featuring the player and server logos."""
    W, H = 850, 320
    frames = []
    num_frames = 20

    member_url = member.display_avatar.with_format("png").with_size(256).url
    server_url = guild.icon.with_format("png").with_size(256).url if guild.icon else None

    async with aiohttp.ClientSession() as session:
        player_img = await fetch_avatar(session, member_url, 150)
        server_img = await fetch_avatar(session, server_url, 150)

    # Fonts
    title_font = load_font(34, bold=True)
    name_font = load_font(28, bold=True)
    sub_font = load_font(19, bold=False)

    # Generate background stars for cosmic/rift theme
    random.seed(member.id)
    stars = [
        (random.randint(25, W - 25), random.randint(25, H - 25), random.uniform(1.5, 3.5), random.uniform(0, math.pi * 2))
        for _ in range(35)
    ]

    # Coordinates
    left_center = (145, 155)    # Player logo position
    right_center = (705, 155)   # Server logo position
    text_center_x = W // 2

    display_name = member.display_name
    if len(display_name) > 18:
        display_name = display_name[:17] + "..."

    for f in range(num_frames):
        progress = f / num_frames
        angle = progress * 2 * math.pi

        # Base dark gradient background
        base = Image.new("RGBA", (W, H), (14, 16, 28, 255))
        draw = ImageDraw.Draw(base)

        # Subtle inner card panel
        draw.rounded_rectangle(
            [14, 14, W - 14, H - 14],
            radius=24,
            fill=(22, 26, 44, 255),
            outline=(60, 75, 125, 255),
            width=2
        )

        # Animated twinkling stars
        for sx, sy, sr, phase in stars:
            brightness = int(140 + 115 * math.sin(angle + phase))
            star_color = (brightness, brightness, 255, 255)
            draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=star_color)

        # Animated glowing rings around both logos (pulsing cyan & violet)
        pulse = int(6 + 4 * math.sin(angle))
        cyan_glow = (0, int(190 + 65 * math.sin(angle)), 255, 255)
        violet_glow = (int(165 + 70 * math.cos(angle)), 85, 255, 255)

        # Player Ring (Left)
        draw.ellipse(
            [left_center[0] - 75 - pulse, left_center[1] - 75 - pulse,
             left_center[0] + 75 + pulse, left_center[1] + 75 + pulse],
            outline=cyan_glow,
            width=4
        )
        # Server Ring (Right)
        draw.ellipse(
            [right_center[0] - 75 - pulse, right_center[1] - 75 - pulse,
             right_center[0] + 75 + pulse, right_center[1] + 75 + pulse],
            outline=violet_glow,
            width=4
        )

        # Paste Player Logo & Server Logo
        base.paste(player_img, (left_center[0] - 75, left_center[1] - 75), player_img)
        base.paste(server_img, (right_center[0] - 75, right_center[1] - 75), server_img)

        # Animated energy wave / divider bar in the center
        bar_width = int(180 + 40 * math.sin(angle))
        draw.rounded_rectangle(
            [text_center_x - bar_width // 2, 168, text_center_x + bar_width // 2, 173],
            radius=3,
            fill=cyan_glow
        )

        # Center Typography
        draw.text((text_center_x, 78), "WELCOME PLAYER", font=title_font, fill=(255, 255, 255, 255), anchor="mm")
        draw.text((text_center_x, 132), display_name, font=name_font, fill=cyan_glow, anchor="mm")
        draw.text((text_center_x, 205), f"Welcome to {guild.name}!", font=sub_font, fill=(215, 220, 240, 255), anchor="mm")
        draw.text((text_center_x, 238), f"Member #{guild.member_count}", font=sub_font, fill=(145, 160, 200, 255), anchor="mm")

        # Bottom small labels under avatars
        draw.text((left_center[0], 255), "NEW CHALLENGER", font=load_font(13, bold=True), fill=cyan_glow, anchor="mm")
        draw.text((right_center[0], 255), "SERVER HOST", font=load_font(13, bold=True), fill=violet_glow, anchor="mm")

        # Convert frame for GIF quantization
        frames.append(base.convert("P", palette=Image.Palette.ADAPTIVE, colors=256))

    buffer = io.BytesIO()
    frames[0].save(
        buffer,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=65,  # ~15 FPS smooth loop
        loop=0,
        optimize=True
    )
    buffer.seek(0)
    return buffer

# --- BOT EVENTS & COMMANDS ---
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    bot.loop.create_task(start_web_server())

@bot.event
async def on_member_join(member: discord.Member):
    guild = member.guild
    channel = discord.utils.find(lambda c: WELCOME_CHANNEL_NAME in c.name.lower(), guild.text_channels)
    if not channel:
        return

    rules_ch = discord.utils.find(lambda c: RULES_CHANNEL_NAME in c.name.lower(), guild.text_channels)
    roles_ch = discord.utils.find(lambda c: ROLES_CHANNEL_NAME in c.name.lower(), guild.text_channels)

    rules_mention = rules_ch.mention if rules_ch else "#rules"
    roles_mention = roles_ch.mention if roles_ch else "#self-roles"

    try:
        gif_buffer = await create_animated_welcome_board(member, guild)
        file = discord.File(fp=gif_buffer, filename=f"welcome_{member.id}.gif")

        welcome_msg = (
            f"⚡ **A new rift has opened!** Welcome {member.mention} to **{guild.name}**!\n"
            f"📜 Check out {rules_mention} and grab your roles in {roles_mention}."
        )
        await channel.send(content=welcome_msg, file=file)
    except Exception as e:
        print(f"Error generating welcome GIF: {e}")
        await channel.send(f"Welcome {member.mention} to **{guild.name}**!")

@bot.command(name="testwelcome")
@commands.has_permissions(administrator=True)
async def test_welcome(ctx):
    """Test the animated welcome board without needing someone to leave and rejoin."""
    async with ctx.typing():
        gif_buffer = await create_animated_welcome_board(ctx.author, ctx.guild)
        file = discord.File(fp=gif_buffer, filename=f"welcome_{ctx.author.id}.gif")
        await ctx.send(
            content=f"⚡ **Previewing Animated Welcome Board for {ctx.author.mention}:**",
            file=file
        )

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("DISCORD_TOKEN environment variable is missing!")
    bot.run(TOKEN)
