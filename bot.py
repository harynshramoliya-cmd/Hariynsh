import datetime
import os
import threading
import discord
from discord.ext import commands
from flask import Flask

# ------------------------------------------------------------------
# FLASK KEEP-ALIVE SERVER (For Render 24/7 Hosting)
# ------------------------------------------------------------------
app = Flask(__name__)


@app.route("/")
def home():
    return "Galactic Dimension Rifter Bot is online!"


def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = threading.Thread(target=run_web_server, daemon=True)
    t.start()


# ------------------------------------------------------------------
# DISCORD BOT SETUP
# ------------------------------------------------------------------
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name} | Galactic Dimension Rifter Leveling System Online")


def build_level_up_payload(member: discord.Member, new_level: int):
    """Build the embed (and optional ping content) for each milestone level."""
    avatar_url = member.display_avatar.url
    now = datetime.datetime.now(datetime.timezone.utc)

    # ------------------------------------------------------------------
    # CLEAN DARK-THEME EMBEDS (Levels 1, 5, 15, 30)
    # ------------------------------------------------------------------
    if new_level == 1:
        embed = discord.Embed(
            title="🌑 First Spark • Level 1",
            description=(
                f"Welcome to the grid, {member.mention}. You have taken your first step "
                f"into **Galactic Dimension Rifter** and reached **Level 1**."
            ),
            color=0x161822,  # Deep obsidian slate
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Initiate", icon_url=avatar_url)
        embed.add_field(name="Status", value="Signal detected in the outer sector.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 5", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier I")
        return None, embed

    elif new_level == 5:
        embed = discord.Embed(
            title="🌘 Orbit Stabilized • Level 5",
            description=(
                f"Steady momentum, {member.mention}! You have locked into orbit at **Level 5**."
            ),
            color=0x1B263B,  # Midnight steel blue
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Scout", icon_url=avatar_url)
        embed.add_field(name="Unlocked", value="Member progression badge & channel access.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 15", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier II")
        return None, embed

    elif new_level == 15:
        embed = discord.Embed(
            title="🌌 Nebula Pathfinder • Level 15",
            description=(
                f"Clean ascent, {member.mention}! You have navigated through the starfield "
                f"to claim **Level 15**."
            ),
            color=0x1F2041,  # Deep indigo void
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Pathfinder", icon_url=avatar_url)
        embed.add_field(name="Perk Unlocked", value="Access to Tier 1 special channels.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 30", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier III")
        return None, embed

    elif new_level == 30:
        embed = discord.Embed(
            title="🕳️ Event Horizon • Level 30",
            description=(
                f"Gravity bends around your presence, {member.mention}. "
                f"You have crossed into **Level 30**."
            ),
            color=0x231942,  # Dark ultraviolet eclipse
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Vanguard", icon_url=avatar_url)
        embed.add_field(name="Perk Unlocked", value="Vanguard Role & Priority Media Perms.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 50 (Rift Threshold)", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier IV")
        return None, embed

    # ------------------------------------------------------------------
    # LEVEL 50: CLEAN DARK THEME + EXTRA IMPACT & DIMENSION-BREAKING VISUALS
    # ------------------------------------------------------------------
    elif new_level == 50:
        embed = discord.Embed(
            title="⚡🌀 DIMENSIONAL RIFT BREACHED • LEVEL 50! 🌀⚡",
            description=(
                "```ansi\n"
                "\u001b[1;35m[ RIFT ALERT // MULTIVERSE FRACTURE DETECTED ]\u001b[0m\n"
                "```\n"
                f"**{member.mention} HAS TORN OPEN THE SKY AT LEVEL 50!**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Reality fractures across the Spider-Verse as pure cosmic energy surges "
                "through the dark void. A new Veteran Rifter has emerged!"
            ),
            color=0x140F2D,  # Ultra-dark cosmic obsidian with neon fracture framing
            timestamp=now,
        )
        embed.set_author(name=f"⚡ {member.display_name} • VETERAN RIFTER", icon_url=avatar_url)
        embed.add_field(
            name="💠 Dimensional Impact",
            value="• **Exclusive VIP Veteran Role** unlocked\n• **Custom Cosmic Name Color** granted",
            inline=False,
        )
        embed.add_field(name="🌌 Sector Status", value="Spacetime cracked • Tier V", inline=True)
        embed.add_field(name="🎯 Next Rift", value="Level 75", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Apex & First Dimension Break")
        return None, embed

    # ------------------------------------------------------------------
    # LEVEL 75: DIMENSION-BREAKING VISUALS
    # ------------------------------------------------------------------
    elif new_level == 75:
        embed = discord.Embed(
            title="💥🌌 SPACETIME SHATTERED • LEVEL 75 REACHED! 🌌💥",
            description=(
                "```ansi\n"
                "\u001b[1;36m>>> WARNING: MULTIVERSAL COLLISION IN PROGRESS <<<\u001b[0m\n"
                "```\n"
                f"**{member.mention} JUST OBLITERATED DIMENSIONAL BOUNDARIES AT LEVEL 75!**\n"
                "╔════════════════════════════════════╗\n"
                "║   REALITY MATRIX: UNSTABLE (75%)   ║\n"
                "╚════════════════════════════════════╝\n"
                "Shockwaves tear across every timeline and universe in the server. "
                "Only the highest legends survive this rift!"
            ),
            color=0x7B2CBF,  # Electric dimensional violet
            timestamp=now,
        )
        embed.set_author(name=f"🌀 {member.display_name} • ELITE DIMENSION RIFTER", icon_url=avatar_url)
        embed.add_field(
            name="⚡ Rift Mastery Rewards",
            value="• **Elite Dimension Rifter Role**\n• **Priority Voice & Stage Access**\n• **Dimensional Trail Emblem**",
            inline=False,
        )
        embed.set_image(url=avatar_url)
        embed.set_footer(text="GDR • Multiverse Fracture Tier • Level 75")
        return None, embed

    # ------------------------------------------------------------------
    # LEVEL 100: DIMENSION-BREAKING VISUALS + MASSIVE SERVER-SHAKING @EVERYONE PING
    # ------------------------------------------------------------------
    elif new_level == 100:
        ping_content = (
            "# 🚨🌌 @everyone • MULTIVERSAL CATACLYSM • LEVEL 100! 🌌🚨\n"
            f"**{member.mention} HAS BROKEN EVERY DIMENSION IN THE SERVER!**"
        )
        embed = discord.Embed(
            title="☄️💥 THE MULTIVERSE HAS COLLAPSED • LEVEL 100 SOVEREIGN! 💥☄️",
            description=(
                "```ansi\n"
                "\u001b[1;31m[ CRITICAL OMEGA EVENT // ALL DIMENSIONS SHATTERED ]\u001b[0m\n"
                "\u001b[1;33m>>> SERVER-WIDE SEISMIC SHOCKWAVE DETECTED <<<\u001b[0m\n"
                "```\n"
                "┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                f"┃  👑 **NEW GALACTIC SOVEREIGN:** {member.display_name.upper()}  ┃\n"
                "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                f"**BOW BEFORE {member.mention}!**\n"
                "All 100 dimensional seals have been annihilated! Every channel, timeline, "
                "and universe across **Galactic Dimension Rifter** trembles under this historic ascent!"
            ),
            color=0xFF1E42,  # Supernova crimson shockwave
            timestamp=now,
        )
        embed.set_author(
            name=f"👑⚡ {member.display_name} • GALACTIC RIFTER SOVEREIGN (LVL 100)",
            icon_url=avatar_url,
        )
        embed.add_field(
            name="🏆 SUPREME OMEGA HONORS",
            value=(
                "• **Galactic Rifter Sovereign Role** (Top of Member List)\n"
                "• **Permanent Hall of Legends Induction**\n"
                "• **Full Multiversal VIP & Custom Command Privileges**"
            ),
            inline=False,
        )
        embed.add_field(name="🌌 Reality Integrity", value="0.00% — SHATTERED", inline=True)
        embed.add_field(name="⚡ Power Level", value="MAXIMUM • LEVEL 100", inline=True)
        embed.set_image(url=avatar_url)
        embed.set_footer(text="GALACTIC DIMENSION RIFTER • OMEGA LEVEL 100 EVENT")
        return ping_content, embed

    return None, None


async def handle_level_up(message: discord.Message, member: discord.Member, new_level: int):
    channel = message.channel
    ping_content, embed = build_level_up_payload(member, new_level)
    if embed is None:
        return

    # Allow @everyone only on Level 100
    allowed_mentions = discord.AllowedMentions(
        everyone=(new_level == 100),
        users=True,
        roles=False,
    )
    await channel.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)


@bot.command()
@commands.has_permissions(administrator=True)
async def testlevel(ctx: commands.Context, member: discord.Member, level: int):
    """Simulate a level-up announcement (supported milestones: 1, 5, 15, 30, 50, 75, 100)."""
    ping_content, embed = build_level_up_payload(member, level)
    if embed is None:
        await ctx.send(
            "Supported milestone levels: **1, 5, 15, 30, 50, 75, 100**.",
            delete_after=8,
        )
        return

    allowed_mentions = discord.AllowedMentions(
        everyone=(level == 100),
        users=True,
        roles=False,
    )
    await ctx.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)
    await ctx.send(f"Simulated Level {level} milestone for {member.display_name}.", delete_after=5)


if __name__ == "__main__":
    keep_alive()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise ValueError("Missing DISCORD_TOKEN environment variable in Render!")
    bot.run(token)
