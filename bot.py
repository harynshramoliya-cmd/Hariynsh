import os
import threading
import datetime
import discord
from discord.ext import commands
from flask import Flask

# ======================================================================
# CONFIGURATION
# ======================================================================
BOT_TOKEN = "MTU4Mjc1MjIyMDkwMDc1NzUwNg.GrKiMB.jTbrwUIA2oEnFzvWxpURZya2kMvgss4J6Z_BIA"  # Replace with your new Discord Bot Token
ALERT_CHANNEL_ID = 1583218209480515706          # Replace with your level-up announcements channel numeric ID
GENERAL_CHAT_ID = 1582697485539745864            # Replace with your general chat channel numeric ID

# ======================================================================
# KEEP-ALIVE WEB SERVER (Required for Render Free Web Service)
# ======================================================================
app = Flask(__name__)

@app.route("/")
def health_check():
    return "Galactic Dimension Rifter Leveling Bot is online!", 200

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# ======================================================================
# DISCORD BOT SETUP
# ======================================================================
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

def _parse_channel_id(raw_value) -> int | None:
    """Validate and convert a channel ID setting to a positive integer."""
    if isinstance(raw_value, int):
        return raw_value if raw_value > 0 else None
    raw = str(raw_value).strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else None

async def get_announcement_channel(guild: discord.Guild | None = None) -> discord.abc.Messageable | None:
    """Resolve the configured ALERT_CHANNEL_ID target channel (cache first, API fetch fallback)."""
    channel_id = _parse_channel_id(ALERT_CHANNEL_ID)
    if channel_id is None:
        return None
    channel = bot.get_channel(channel_id)
    if channel is None and guild is not None:
        channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"[LevelBot] Failed to resolve ALERT_CHANNEL_ID={channel_id}: {exc}")
            return None
    if isinstance(channel, discord.abc.Messageable):
        return channel
    return None

@bot.event
async def on_ready():
    channel_id = _parse_channel_id(ALERT_CHANNEL_ID)
    if channel_id is None:
        channel_status = "NOT CONFIGURED (set ALERT_CHANNEL_ID to your numeric channel ID)"
    else:
        target = await get_announcement_channel()
        channel_status = f"#{target.name} ({channel_id})" if target else f"UNRESOLVED ({channel_id})"
    
    print(
        f"Logged in as {bot.user.name} | Galactic Dimension Rifter Leveling System Online | "
        f"Target Channel: {channel_status}"
    )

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
                "║ REALITY MATRIX: UNSTABLE (75%) ║\n"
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
                f"┃ 👑 **NEW GALACTIC SOVEREIGN:** {member.display_name.upper()} ┃\n"
                "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                f"**BOW BEFORE {member.mention}!**\n"
                "All 100 dimensional seals have been annihilated! Every channel, timeline, "
                "and universe across **Galactic Dimension Rifter** trembles under this historic ascent!"
            ),
            color=0xFF1E42,  # Supernova crimson shockwave
            timestamp=now,
        )
        embed.set_author(
            name=f"👑⚡ {member.display_name} • GALACTIC RIFTER SOVEREIGN (LVL 100)", icon_url=avatar_url,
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

async def send_level_announcement(member: discord.Member, new_level: int, guild: discord.Guild | None = None) -> bool:
    """Send a milestone level-up embed strictly to the configured ALERT_CHANNEL_ID."""
    ping_content, embed = build_level_up_payload(member, new_level)
    if embed is None:
        return False
    channel_id = _parse_channel_id(ALERT_CHANNEL_ID)
    if channel_id is None:
        print("[LevelBot] Announcement skipped: ALERT_CHANNEL_ID is not set.")
        return False
    target_channel = await get_announcement_channel(guild or member.guild)
    if target_channel is None:
        print(f"[LevelBot] Announcement skipped: ALERT_CHANNEL_ID={channel_id} could not be resolved.")
        return False
    
    allowed_mentions = discord.AllowedMentions(
        everyone=(new_level == 100),
        users=True,
        roles=False,
    )
    await target_channel.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)
    return True

async def handle_level_up(message: discord.Message, member: discord.Member, new_level: int):
    """Route level-up announcements to ALERT_CHANNEL_ID instead of message.channel."""
    await send_level_announcement(member, new_level, guild=message.guild)

@bot.command()
@commands.has_permissions(administrator=True)
async def testlevel(ctx: commands.Context, member: discord.Member, level: int):
    """Simulate a level-up announcement in the configured ALERT_CHANNEL_ID (milestones: 1, 5, 15, 30, 50, 75, 100)."""
    ping_content, embed = build_level_up_payload(member, level)
    if embed is None:
        await ctx.send(
            "Supported milestone levels: **1, 5, 15, 30, 50, 75, 100**.",
            delete_after=8,
        )
        return
    channel_id = _parse_channel_id(ALERT_CHANNEL_ID)
    if channel_id is None:
        await ctx.send(
            "❌ `ALERT_CHANNEL_ID` is not set. Open `bot.py` and set `ALERT_CHANNEL_ID` to your target channel's numeric ID.",
            delete_after=10,
        )
        return
    sent = await send_level_announcement(member, level, guild=ctx.guild)
    if not sent:
        await ctx.send(
            f" to `ALERT_CHANNEL_ID = {channel_id}`. Check your numeric channel ID and bot permissions.",
            delete_after=10,
        )
        return
    await ctx.send(
        f"✅ Simulated Level {level} milestone for {member.display_name} in <#{channel_id}>.",
        delete_after=6,
    )

if __name__ == "__main__":
    token = os.environ.get("BOT_TOKEN", BOT_TOKEN).strip()
    if not token or token == "YOUR_BOT_TOKEN":
        raise RuntimeError("BOT_TOKEN is missing or still set to YOUR_BOT_TOKEN.")
    
    threading.Thread(target=run_web_server, daemon=True).start()
    bot.run(token)
```[span_0](end_span)[span_1](end_span)[span_2](end_span)
          
