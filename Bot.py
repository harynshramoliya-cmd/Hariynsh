import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import discord
from discord.ext import commands


class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()


threading.Thread(target=start_health_server, daemon=True).start()

intents = discord.Intents.default()
intents.guilds = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.command()
@commands.has_permissions(administrator=True)
async def setup(ctx):
    guild = ctx.guild
    await ctx.send("⚙️ Building server layout...")

    # 1. Create Roles
    roles_data = [
        ("Admin", discord.Color.from_rgb(255, 165, 2), discord.Permissions(administrator=True)),
        ("Moderator", discord.Color.from_rgb(46, 213, 115), discord.Permissions(kick_members=True, ban_members=True, manage_messages=True)),
        ("VIP", discord.Color.from_rgb(30, 144, 255), discord.Permissions.none()),
        ("Member", discord.Color.from_rgb(206, 214, 224), discord.Permissions.none()),
    ]
    created_roles = {}
    for name, color, perms in roles_data:
        role = await guild.create_role(name=name, color=color, permissions=perms, hoist=True)
        created_roles[name] = role

    # 2. Define Structure
    structure = {
        "╭・INFORMATION": {
            "read_only": True,
            "text": ["┣・📜・rules", "┣・📢・announcements", "┣・🎭・self-roles", "┣・👋・welcomes", "╰・🎫・support-tickets"],
            "voice": []
        },
        "╭・COMMUNITY HUB": {
            "read_only": False,
            "text": ["┣・💭・general-chat", "┣・🖼️・media-and-clips", "┣・🎨・art-and-creations", "┣・🤖・bot-commands", "╰・💡・suggestions"],
            "voice": []
        },
        "╭・GAMING &amp; ANIME": {
            "read_only": False,
            "text": ["┣・📰・gaming-news", "┣・⚔️・lfg-teammates", "┣・🌸・anime-and-manga", "╰・🏆・tournaments"],
            "voice": []
        },
        "╭・VOICE LOUNGES": {
            "read_only": False,
            "text": [],
            "voice": ["┣・🛋️・Chill Lounge 1", "┣・🛋️・Chill Lounge 2", "┣・🎧・Gaming Squad", "╰・🎵・Music &amp; AFK"]
        }
    }

    # 3. Create Categories &amp; Channels
    for cat_name, data in structure.items():
        overwrites = {}
        if data["read_only"]:
            overwrites[guild.default_role] = discord.PermissionOverwrite(send_messages=False, view_channel=True)
            overwrites[created_roles["Moderator"]] = discord.PermissionOverwrite(send_messages=True)

        category = await guild.create_category(cat_name, overwrites=overwrites)
        for ch_name in data["text"]:
            await guild.create_text_channel(ch_name, category=category)
        for vc_name in data["voice"]:
            await guild.create_voice_channel(vc_name, category=category)

    # 4. Staff Category (Hidden)
    staff_overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        created_roles["Moderator"]: discord.PermissionOverwrite(view_channel=True, send_messages=True)
    }
    staff_cat = await guild.create_category("╭・STAFF AREA", overwrites=staff_overwrites)
    await guild.create_text_channel("┣・💬・staff-chat", category=staff_cat)
    await guild.create_text_channel("╰・📋・mod-logs", category=staff_cat)
    await guild.create_voice_channel("🔊・Staff Meeting", category=staff_cat)

    await ctx.send("✅ Server interface setup complete!")


bot.run(os.getenv("DISCORD_TOKEN"))

