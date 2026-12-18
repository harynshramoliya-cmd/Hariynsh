import datetime
import os
import random
import sqlite3
import threading
import time
import discord
from discord.ext import commands, tasks
from flask import Flask

# ------------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------------
MULTIVERSE_LOGS_CHANNEL_ID = 1583218209480515706
DB_PATH = "gdr_xp.db"

TEXT_XP_MIN = 10
TEXT_XP_MAX = 18
TEXT_COOLDOWN_SECONDS = 5
VOICE_XP_PER_MINUTE = 8

# Exact Discord role names to assign and replace at each milestone
MILESTONE_ROLES = {
    1: "Earth-616 Visitor",
    5: "Anomaly",
    15: "Rift Jumper",
    30: "Spider-Society Recruit",
    50: "Dimension Stabilizer",
    75: "Multiverse Sentinel",
    100: "Canon Keeper",
}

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
# SQLITE DATABASE & XP CURVE
# ------------------------------------------------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            xp INTEGER DEFAULT 0,
            level INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def get_xp_for_next_level(level: int) -> int:
    """Easy up to level 30, super hard after level 30."""
    if level < 30:
        return 50 + (level * 35)
    # Steep jump after level 30
    over = level - 30
    return 1200 + (over * 600) + ((over ** 2) * 180)


def get_milestone_for_level(level: int):
    """Return the highest milestone level reached (1, 5, 15, 30, 50, 75, 100), or None."""
    reached = [lvl for lvl in MILESTONE_ROLES if level >= lvl]
    return max(reached) if reached else None


def get_dimension_rank_name(level: int) -> str:
    milestone = get_milestone_for_level(level)
    if milestone is None:
        return "Earth-616 Visitor"
    return MILESTONE_ROLES[milestone]


def build_progress_bar(current: int, needed: int, length: int = 14) -> str:
    if needed <= 0:
        needed = 1
    ratio = min(max(current / needed, 0.0), 1.0)
    filled = int(round(ratio * length))
    empty = length - filled
    return f"`[{'▓' * filled}{'░' * empty}]` **{int(ratio * 100)}%**"


def get_user_data(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT xp, level FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row is None:
        c.execute("INSERT INTO users (user_id, xp, level) VALUES (?, 0, 0)", (user_id,))
        conn.commit()
        row = (0, 0)
    conn.close()
    return row[0], row[1]


def add_xp(user_id: int, amount: int):
    """Add XP to a user and return (new_xp, old_level, new_level)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT xp, level FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row is None:
        xp, level = 0, 0
        c.execute("INSERT INTO users (user_id, xp, level) VALUES (?, 0, 0)", (user_id,))
    else:
        xp, level = row

    old_level = level
    xp += amount

    while xp >= get_xp_for_next_level(level):
        xp -= get_xp_for_next_level(level)
        level += 1

    c.execute("UPDATE users SET xp = ?, level = ? WHERE user_id = ?", (xp, level, user_id))
    conn.commit()
    conn.close()
    return xp, old_level, level


# ------------------------------------------------------------------
# DISCORD BOT SETUP
# ------------------------------------------------------------------
intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)
xp_cooldowns = {}


# ------------------------------------------------------------------
# ROLE AUTO-ASSIGN & REPLACE
# ------------------------------------------------------------------
async def sync_level_role(member: discord.Member, new_level: int):
    """Assign the matching milestone role and remove any older/other milestone roles."""
    target_milestone = get_milestone_for_level(new_level)
    if target_milestone is None:
        return

    guild = member.guild
    bot_member = guild.me
    if bot_member is None or not bot_member.guild_permissions.manage_roles:
        print("[ROLE ERROR] Bot is missing the 'Manage Roles' permission.")
        return

    target_role_name = MILESTONE_ROLES[target_milestone]
    target_role = discord.utils.get(guild.roles, name=target_role_name)
    if target_role is None:
        print(
            f"[ROLE WARNING] Role '{target_role_name}' not found in '{guild.name}'. "
            "Create it with this exact name in Server Settings -> Roles."
        )
        return

    if target_role.position >= bot_member.top_role.position:
        print(
            f"[ROLE ERROR] Cannot assign '{target_role.name}' because it is above "
            f"or equal to the bot's highest role ('{bot_member.top_role.name}')."
        )
        return

    milestone_role_names = set(MILESTONE_ROLES.values())
    roles_to_remove = [
        role
        for role in member.roles
        if role.name in milestone_role_names
        and role.id != target_role.id
        and role.position < bot_member.top_role.position
    ]

    blocked_roles = [
        role.name
        for role in member.roles
        if role.name in milestone_role_names
        and role.id != target_role.id
        and role.position >= bot_member.top_role.position
    ]
    if blocked_roles:
        print(
            f"[ROLE WARNING] Could not remove role(s) {blocked_roles} from "
            f"{member.display_name} because they are above or equal to the bot's role."
        )

    try:
        if roles_to_remove:
            await member.remove_roles(
                *roles_to_remove,
                reason=f"GDR Level-Up: replaced with Level {new_level} role '{target_role.name}'",
            )
        if target_role not in member.roles:
            await member.add_roles(
                target_role,
                reason=f"GDR Level-Up: reached Level {new_level}",
            )
    except discord.Forbidden:
        print(
            f"[ROLE ERROR] Missing permission to update roles for {member.display_name}. "
            "Check 'Manage Roles' and role hierarchy."
        )
    except discord.HTTPException as e:
        print(f"[ROLE ERROR] Discord API error updating roles for {member.display_name}: {e}")


# ------------------------------------------------------------------
# LEVEL-UP EMBEDS
# ------------------------------------------------------------------
def build_level_up_payload(member: discord.Member, new_level: int):
    """Build the embed (and optional ping content) for each level."""
    avatar_url = member.display_avatar.url
    now = datetime.datetime.now(datetime.timezone.utc)

    # ------------------------------------------------------------------
    # CLEAN DARK-THEME EMBEDS (Milestones 1, 5, 15, 30)
    # ------------------------------------------------------------------
    if new_level == 1:
        embed = discord.Embed(
            title="🌑 First Spark • Level 1",
            description=(
                f"Welcome to the grid, {member.mention}. You have taken your first step "
                f"into **Galactic Dimension Rifter** and reached **Level 1**."
            ),
            color=0x161822,
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Earth-616 Visitor", icon_url=avatar_url)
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
            color=0x1B263B,
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Anomaly", icon_url=avatar_url)
        embed.add_field(name="Unlocked", value="Member progression badge & channel access.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 15", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier II")
        return None, embed

    elif new_level == 15:
        embed = discord.Embed(
            title="🌌 Rift Jumper • Level 15",
            description=(
                f"Clean ascent, {member.mention}! You have navigated through the starfield "
                f"to claim **Level 15**."
            ),
            color=0x1F2041,
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Rift Jumper", icon_url=avatar_url)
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
            color=0x231942,
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Spider-Society Recruit", icon_url=avatar_url)
        embed.add_field(name="Perk Unlocked", value="Spider-Society Recruit Role & Priority Media Perms.", inline=True)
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
                "through the dark void. A new Dimension Stabilizer has emerged!"
            ),
            color=0x140F2D,
            timestamp=now,
        )
        embed.set_author(name=f"⚡ {member.display_name} • DIMENSION STABILIZER", icon_url=avatar_url)
        embed.add_field(
            name="💠 Dimensional Impact",
            value="• **Dimension Stabilizer Role** unlocked\n• **Custom Cosmic Name Color** granted",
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
            color=0x7B2CBF,
            timestamp=now,
        )
        embed.set_author(name=f"🌀 {member.display_name} • MULTIVERSE SENTINEL", icon_url=avatar_url)
        embed.add_field(
            name="⚡ Rift Mastery Rewards",
            value="• **Multiverse Sentinel Role**\n• **Priority Voice & Stage Access**\n• **Dimensional Trail Emblem**",
            inline=False,
        )
        embed.set_image(url=avatar_url)
        embed.set_footer(text="GDR • Multiverse Fracture Tier • Level 75")
        return None, embed

    # ------------------------------------------------------------------
    # LEVEL 100: DIMENSION-BREAKING VISUALS + @EVERYONE PING
    # ------------------------------------------------------------------
    elif new_level == 100:
        ping_content = (
            "# 🚨🌌 @everyone • MULTIVERSAL CATACLYSM • LEVEL 100! 🌌🚨\n"
            f"**{member.mention} HAS BROKEN EVERY DIMENSION IN THE SERVER!**"
        )
        embed = discord.Embed(
            title="☄️💥 THE MULTIVERSE HAS COLLAPSED • LEVEL 100 CANON KEEPER! 💥☄️",
            description=(
                "```ansi\n"
                "\u001b[1;31m[ CRITICAL OMEGA EVENT // ALL DIMENSIONS SHATTERED ]\u001b[0m\n"
                "\u001b[1;33m>>> SERVER-WIDE SEISMIC SHOCKWAVE DETECTED <<<\u001b[0m\n"
                "```\n"
                "┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
                f"┃  👑 **NEW CANON KEEPER:** {member.display_name.upper()}  ┃\n"
                "┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
                f"**BOW BEFORE {member.mention}!**\n"
                "All 100 dimensional seals have been annihilated! Every channel, timeline, "
                "and universe across **Galactic Dimension Rifter** trembles under this historic ascent!"
            ),
            color=0xFF1E42,
            timestamp=now,
        )
        embed.set_author(
            name=f"👑⚡ {member.display_name} • CANON KEEPER (LVL 100)",
            icon_url=avatar_url,
        )
        embed.add_field(
            name="🏆 SUPREME OMEGA HONORS",
            value=(
                "• **Canon Keeper Role** (Top of Member List)\n"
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

    # ------------------------------------------------------------------
    # STANDARD LEVEL-UP POPUP (Every other level)
    # ------------------------------------------------------------------
    else:
        rank_name = get_dimension_rank_name(new_level)
        embed = discord.Embed(
            title=f"✨ Dimensional Surge • Level {new_level}",
            description=(
                f"{member.mention} absorbed cosmic energy and ascended to **Level {new_level}**!\n"
                f"Current Rank: **{rank_name}**"
            ),
            color=0x161822 if new_level < 30 else 0x3A0CA3,
            timestamp=now,
        )
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Multiverse Logs")
        return None, embed


async def announce_level_up(member: discord.Member, new_level: int):
    # Sync role first so the member receives their rank even if the log channel is unavailable
    await sync_level_role(member, new_level)

    channel = bot.get_channel(MULTIVERSE_LOGS_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(MULTIVERSE_LOGS_CHANNEL_ID)
        except Exception:
            print(f"Could not find multiverse-logs channel ({MULTIVERSE_LOGS_CHANNEL_ID})")
            return

    ping_content, embed = build_level_up_payload(member, new_level)
    allowed_mentions = discord.AllowedMentions(
        everyone=(new_level == 100),
        users=True,
        roles=False,
    )
    await channel.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)


# ------------------------------------------------------------------
# BACKGROUND TASK: VOICE CHANNEL XP (Every 1 Minute)
# ------------------------------------------------------------------
@tasks.loop(minutes=1)
async def voice_xp_loop():
    for guild in bot.guilds:
        afk_channel = guild.afk_channel
        for vc in guild.voice_channels:
            if afk_channel and vc.id == afk_channel.id:
                continue
            for member in vc.members:
                if member.bot:
                    continue
                if member.voice and (member.voice.self_deaf or member.voice.deaf):
                    continue
                _, old_level, new_level = add_xp(member.id, VOICE_XP_PER_MINUTE)
                if new_level > old_level:
                    await announce_level_up(member, new_level)


@voice_xp_loop.before_loop
async def before_voice_xp_loop():
    await bot.wait_until_ready()


# ------------------------------------------------------------------
# EVENTS
# ------------------------------------------------------------------
@bot.event
async def on_ready():
    init_db()
    if not voice_xp_loop.is_running():
        voice_xp_loop.start()
    print(f"Logged in as {bot.user.name} | Galactic Dimension Rifter Leveling System Online")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return

    # Give XP in every channel (with 5s cooldown per user)
    now_ts = time.time()
    last_xp_time = xp_cooldowns.get(message.author.id, 0)
    if now_ts - last_xp_time >= TEXT_COOLDOWN_SECONDS:
        xp_cooldowns[message.author.id] = now_ts
        gained = random.randint(TEXT_XP_MIN, TEXT_XP_MAX)
        _, old_level, new_level = add_xp(message.author.id, gained)
        if new_level > old_level:
            await announce_level_up(message.author, new_level)

    await bot.process_commands(message)


# ------------------------------------------------------------------
# COMMANDS
# ------------------------------------------------------------------
@bot.command(aliases=["level", "progress", "xp"])
async def rank(ctx: commands.Context, member: discord.Member = None):
    """Check your dimensional level & XP progress (multiverse-logs only)."""
    if ctx.channel.id != MULTIVERSE_LOGS_CHANNEL_ID:
        try:
            await ctx.message.delete()
        except Exception:
            pass
        await ctx.send(
            f"{ctx.author.mention}, please check your progress in <#{MULTIVERSE_LOGS_CHANNEL_ID}>!",
            delete_after=6,
        )
        return

    target = member or ctx.author
    xp, level = get_user_data(target.id)
    needed_xp = get_xp_for_next_level(level)
    rank_name = get_dimension_rank_name(level)
    bar = build_progress_bar(xp, needed_xp)

    color = 0x161822
    if level >= 100:
        color = 0xFF1E42
    elif level >= 75:
        color = 0x7B2CBF
    elif level >= 50:
        color = 0x140F2D
    elif level >= 30:
        color = 0x231942

    embed = discord.Embed(
        title=f"🌌 DIMENSIONAL SCAN // {target.display_name.upper()}",
        description=(
            f"**Rank:** `{rank_name}`\n"
            f"**Current Level:** `{level}`\n"
            f"**Dimensional Energy (XP):** `{xp:,} / {needed_xp:,}`\n\n"
            f"**Next Rift Progress:**\n{bar}"
        ),
        color=color,
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.set_footer(text="GDR • Multiverse Progress Telemetry")
    await ctx.send(embed=embed)


@bot.command()
@commands.has_permissions(administrator=True)
async def testlevel(ctx: commands.Context, member: discord.Member, level: int):
    """Simulate a level-up announcement and role swap in multiverse-logs."""
    await announce_level_up(member, level)
    await ctx.send(
        f"Simulated Level {level} popup & role sync for {member.display_name} in <#{MULTIVERSE_LOGS_CHANNEL_ID}>.",
        delete_after=5,
    )


if __name__ == "__main__":
    keep_alive()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise ValueError("Missing DISCORD_TOKEN environment variable in Render!")
    bot.run(token)
