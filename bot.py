import os
import io
import math
import aiohttp
import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageOps
from keep_alive import keep_alive

# --- CONFIGURATION ---
WELCOME_CHANNEL_ID = 123456789012345678  # <--- PASTE YOUR CHANNEL ID HERE
TOKEN = os.environ.get("DISCORD_TOKEN")  # Store your bot token safely in environment variables

# Setup Intents (Crucial for detecting member joins)
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

async def fetch_avatar(session, url, size=(140, 140)):
    """Downloads and crops an image into a clean circle."""
    async with session.get(str(url)) as resp:
        data = await resp.read()
    
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    img = img.resize(size, Image.Resampling.LANCZOS)
    
    # Create circular mask
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0) + size, fill=255)
    
    output = ImageOps.fit(img, mask.size, centering=(0.5, 0.5))
    output.putalpha(mask)
    return output

def create_animated_welcome(member_avatar, server_icon, username, server_name):
    """Generates a 20-frame animated GIF banner."""
    width, height = 700, 250
    frames = []
    num_frames = 20

    # Load default font (or upload a .ttf font file to your repo for custom styling)
    try:
        font_large = ImageFont.truetype("arial.ttf", 30)
        font_small = ImageFont.truetype("arial.ttf", 20)
    except IOError:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()

    for i in range(num_frames):
        # 1. Dark Cyberpunk/Gaming Gradient Background
        frame = Image.new("RGBA", (width, height), (18, 20, 28, 255))
        draw = ImageDraw.Draw(frame)

        # Animated subtle pulse/wave effect in the background
        progress = i / num_frames
        pulse = int(20 * math.sin(progress * 2 * math.pi))
        
        # Draw animated glowing border
        border_color = (88 + pulse, 101 + pulse, 242, 255) # Discord Blurple glow
        draw.rounded_rectangle([8, 8, width - 8, height - 8], radius=20, outline=border_color, width=4)

        # Animated particle/accent lines
        bar_x = int(50 + (width - 100) * progress)
        draw.line([(50, height - 25), (bar_x, height - 25)], fill=(0, 255, 200, 255), width=4)

        # 2. Paste Member Avatar (Left) with subtle floating animation
        float_y = int(6 * math.sin(progress * 2 * math.pi))
        member_pos = (45, 55 + float_y)
        # Draw glowing ring around member avatar
        draw.ellipse([member_pos[0]-4, member_pos[1]-4, member_pos[0]+144, member_pos[1]+144], outline=(0, 255, 200, 255), width=3)
        frame.paste(member_avatar, member_pos, member_avatar)

        # 3. Paste Server Icon (Right) with opposite floating animation
        server_pos = (width - 185, 55 - float_y)
        draw.ellipse([server_pos[0]-4, server_pos[1]-4, server_pos[0]+144, server_pos[1]+144], outline=(255, 85, 170, 255), width=3)
        frame.paste(server_icon, server_pos, server_icon)

        # 4. Center Text
        welcome_text = "WELCOME TO THE SERVER"
        user_text = username[:18] + ("..." if len(username) > 18 else "")
        sub_text = f"Enjoy your stay in {server_name[:20]}!"

        # Center alignment calculations
        draw.text((width // 2, 70), welcome_text, fill=(0, 255, 200, 255), font=font_small, anchor="mm")
        draw.text((width // 2, 120), user_text, fill=(255, 255, 255, 255), font=font_large, anchor="mm")
        draw.text((width // 2, 170), sub_text, fill=(180, 185, 200, 255), font=font_small, anchor="mm")

        # Convert RGBA to P (Palette) for smooth GIF saving
        frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE))

    # Save GIF to memory buffer
    gif_buffer = io.BytesIO()
    frames[0].save(
        gif_buffer,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=60,  # 60ms per frame (~16 FPS, smooth & fast)
        loop=0
    )
    gif_buffer.seek(0)
    return gif_buffer

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if not channel:
        return

    async with aiohttp.ClientSession() as session:
        # Fetch member avatar
        member_avatar = await fetch_avatar(session, member.display_avatar.url)
        
        # Fetch server icon (fallback to member avatar if server has no icon)
        server_url = member.guild.icon.url if member.guild.icon else member.display_avatar.url
        server_icon = await fetch_avatar(session, server_url)

    # Generate GIF
    gif_file = create_animated_welcome(member_avatar, server_icon, member.display_name, member.guild.name)

    # Send directly as a Discord File Attachment (renders inline automatically)
    file = discord.File(fp=gif_file, filename="welcome.gif")
    await channel.send(content=f"Hey {member.mention}, welcome to **{member.guild.name}**!", file=file)

# Test command so you can preview it without waiting for someone to join
@bot.command()
async def testwelcome(ctx):
    await on_member_join(ctx.author)

if __name__ == "__main__":
    keep_alive()
    bot.run(TOKEN)
  
