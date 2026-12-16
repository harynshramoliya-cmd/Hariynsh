import os
import io
import math
import aiohttp
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# --- BOT SETUP ---
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

WELCOME_CHANNEL_NAME = "welcomes"


async def fetch_avatar(url: str, size: int = 160) -> Image.Image:
    """Download and crop a user's avatar into a circle."""
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.read()

    avatar = Image.open(io.BytesIO(data)).convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)

    circular = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    circular.paste(avatar, (0, 0), mask)
    return circular


def generate_welcome_gif(username: str, member_count: int, avatar: Image.Image) -> io.BytesIO:
    """Generate a looping animated welcome banner GIF."""
    width, height = 800, 300
    num_frames = 24
    frames = []

    try:
        font_large = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except OSError:
        font_large = ImageFont.load_default()
        font_med = ImageFont.load_default()
        font_small = ImageFont.load_default()

    avatar_size = avatar.width
    avatar_x, avatar_y = 65, (height - avatar_size) // 2

    for i in range(num_frames):
        progress = (i / num_frames) * 2 * math.pi
        frame = Image.new("RGBA", (width, height), (18, 20, 32, 255))
        draw = ImageDraw.Draw(frame)

        # Animated subtle gradient glow in background
        glow_shift = int(20 * math.sin(progress))
        draw.ellipse(
            (480 + glow_shift, -80, 920 + glow_shift, 360),
            fill=(88, 101, 242, 45),
        )
        draw.ellipse(
            (-100 - glow_shift, 60, 320 - glow_shift, 440),
            fill=(235, 69, 158, 35),
        )

        # Card border
        draw.rounded_rectangle(
            (12, 12, width - 12, height - 12),
            radius=24,
            outline=(88, 101, 242, 180),
            width=3,
        )

        # Pulsing ring around avatar
        pulse = int(6 + 4 * math.sin(progress))
        ring_box = (
            avatar_x - pulse,
            avatar_y - pulse,
            avatar_x + avatar_size + pulse,
            avatar_y + avatar_size + pulse,
        )
        draw.ellipse(ring_box, outline=(87, 242, 135, 230), width=4)

        # Paste circular avatar
        frame.paste(avatar, (avatar_x, avatar_y), avatar)

        # Text content
        text_x = avatar_x + avatar_size + 45
        draw.text((text_x, 68), "WELCOME TO THE SERVER", font=font_small, fill=(87, 242, 135, 255))

        display_name = username if len(username) <= 18 else username[:17] + "…"
        draw.text((text_x, 102), display_name, font=font_large, fill=(255, 255, 255, 255))

        draw.text(
            (text_x, 162),
            f"You are member #{member_count}!",
            font=font_med,
            fill=(185, 187, 190, 255),
        )

        # Animated progress bar accent at bottom of text block
        bar_width = int(140 + 60 * ((math.sin(progress) + 1) / 2))
        draw.rounded_rectangle(
            (text_x, 212, text_x + bar_width, 218),
            radius=3,
            fill=(88, 101, 242, 255),
        )

        frames.append(frame.convert("P", palette=Image.ADAPTIVE))

    buf = io.BytesIO()
    frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=55,
        loop=0,
    )
    buf.seek(0)
    return buf


async def send_welcome_embed(channel: discord.abc.Messageable, member: discord.Member):
    """Build the GIF and send it inside a Discord Embed so it plays inline."""
    avatar_url = member.display_avatar.replace(format="png", size=256).url
    avatar = await fetch_avatar(avatar_url, size=160)
    gif_buffer = generate_welcome_gif(member.display_name, member.guild.member_count, avatar)

    file = discord.File(fp=gif_buffer, filename="welcome.gif")
    embed = discord.Embed(
        title=f"Welcome, {member.display_name}!",
        description=f"Hey {member.mention}, glad to have you in **{member.guild.name}**!",
        color=discord.Color.blurple(),
    )
    embed.set_image(url="attachment://welcome.gif")
    embed.set_footer(text=f"Member #{member.guild.member_count}")

    await channel.send(embed=embed, file=file)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")


@bot.event
async def on_member_join(member: discord.Member):
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if channel is None:
        channel = member.guild.system_channel
    if channel is not None:
        await send_welcome_embed(channel, member)


@bot.command(name="testwelcome")
async def test_welcome(ctx: commands.Context):
    """Preview the animated welcome embed in the current channel."""
    await send_welcome_embed(ctx.channel, ctx.author)


if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN environment variable is missing.")
    bot.run(token)
