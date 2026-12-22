import datetime
import io
import json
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
SELF_ROLES_CHANNEL_ID = 1582697481056166029

# Private backup channel ID so levels & roles survive Render restarts and redeploys
BACKUP_CHANNEL_ID = int(os.environ.get("BACKUP_CHANNEL_ID", "1583757527315914878"))
BACKUP_FILENAME = "gdr_backup.json"

DB_PATH = os.environ.get("DB_PATH", "gdr_xp.db")

TEXT_XP_MIN = 10
TEXT_XP_MAX = 18
TEXT_COOLDOWN_SECONDS = 5
VOICE_XP_PER_MINUTE = 8

# Exact Discord role names to assign at each milestone
MILESTONE_ROLES = {
    1: "Earth-616 Visitor",
    5: "Anomaly",
    15: "Rift Jumper",
    30: "Spider-Society Recruit",
    50: "Dimension Stabilizer",
    75: "Multiverse Sentinel",
    100: "Canon Keeper",
}

# Seven rainbow self-roles: (Role Name, Hex Color, Emoji, Button Row)
RAINBOW_SELF_ROLES = [
    ("Red", 0xFF2B2B, "🔴", 0),
    ("Orange", 0xFF8C00, "🟠", 0),
    ("Yellow", 0xFFE600, "🟡", 0),
    ("Green", 0x22C55E, "🟢", 0),
    ("Blue", 0x2563EB, "🔵", 1),
    ("Indigo", 0x4F46E5, "🔮", 1),
    ("Violet", 0x9333EA, "🟣", 1),
    ("Black", 0x010101, "⚫", 1),
]
RAINBOW_ROLE_NAMES = {name for name, _, _, _ in RAINBOW_SELF_ROLES}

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
# SQLITE DATABASE, ROLE SAVING & XP CURVE
# ------------------------------------------------------------------
data_dirty = False
has_initialized = False
restoring_members = set()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    conn = get_db_connection()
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
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS member_roles (
            guild_id INTEGER,
            user_id INTEGER,
            role_ids TEXT DEFAULT '[]',
            PRIMARY KEY (guild_id, user_id)
        )
        """
    )
    conn.commit()
    conn.close()


def get_saveable_role_ids(member: discord.Member):
    """Return IDs of all non-@everyone, non-managed roles the member currently has."""
    return [
        role.id
        for role in member.roles
        if not role.is_default() and not role.managed
    ]


def save_member_roles(guild_id: int, user_id: int, role_ids: list):
    """Save a member's role IDs to the database."""
    global data_dirty
    clean_ids = sorted({int(rid) for rid in role_ids})
    conn = get_db_connection()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO member_roles (guild_id, user_id, role_ids)
        VALUES (?, ?, ?)
        ON CONFLICT(guild_id, user_id) DO UPDATE SET role_ids = excluded.role_ids
        """,
        (guild_id, user_id, json.dumps(clean_ids)),
    )
    conn.commit()
    conn.close()
    data_dirty = True


def get_saved_member_roles(guild_id: int, user_id: int):
    """Fetch saved role IDs for a member, or None if no record exists."""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute(
        "SELECT role_ids FROM member_roles WHERE guild_id = ? AND user_id = ?",
        (guild_id, user_id),
    )
    row = c.fetchone()
    conn.close()
    if row is None:
        return None
    try:
        return [int(rid) for rid in json.loads(row[0])]
    except Exception:
        return []


def export_db_snapshot() -> dict:
    """Export all users and saved roles into a JSON-serializable dictionary."""
    conn = get_db_connection()
    c = conn.cursor()

    c.execute("SELECT user_id, xp, level FROM users")
    users = {
        str(uid): {"xp": xp, "level": lvl}
        for uid, xp, lvl in c.fetchall()
    }

    c.execute("SELECT guild_id, user_id, role_ids FROM member_roles")
    member_roles = {}
    for gid, uid, role_ids_json in c.fetchall():
        try:
            role_list = json.loads(role_ids_json)
        except Exception:
            role_list = []
        member_roles[f"{gid}:{uid}"] = role_list

    conn.close()
    return {
        "saved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "users": users,
        "member_roles": member_roles,
    }


def import_db_snapshot(data: dict):
    """Merge a backup snapshot into SQLite without ever rolling back progress."""
    users = data.get("users", {})
    member_roles = data.get("member_roles", {})

    conn = get_db_connection()
    c = conn.cursor()

    for user_id_str, udata in users.items():
        uid = int(user_id_str)
        b_xp = int(udata.get("xp", 0))
        b_level = int(udata.get("level", 0))
        c.execute("SELECT xp, level FROM users WHERE user_id = ?", (uid,))
        row = c.fetchone()
        if row is None:
            c.execute(
                "INSERT INTO users (user_id, xp, level) VALUES (?, ?, ?)",
                (uid, b_xp, b_level),
            )
        else:
            cur_xp, cur_level = row
            if (b_level, b_xp) > (cur_level, cur_xp):
                c.execute(
                    "UPDATE users SET xp = ?, level = ? WHERE user_id = ?",
                    (b_xp, b_level, uid),
                )

    for key, role_ids in member_roles.items():
        if ":" not in key:
            continue
        gid_str, uid_str = key.split(":", 1)
        gid, uid = int(gid_str), int(uid_str)
        c.execute(
            "SELECT role_ids FROM member_roles WHERE guild_id = ? AND user_id = ?",
            (gid, uid),
        )
        row = c.fetchone()
        if row is None:
            c.execute(
                "INSERT INTO member_roles (guild_id, user_id, role_ids) VALUES (?, ?, ?)",
                (gid, uid, json.dumps(sorted({int(r) for r in role_ids}))),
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
    conn = get_db_connection()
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
    global data_dirty
    conn = get_db_connection()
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
    data_dirty = True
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
# RAINBOW COLOUR SELF-ROLES (PERSISTENT BUTTON PANEL)
# ------------------------------------------------------------------
async def ensure_rainbow_roles(guild: discord.Guild):
    """Find or create the 7 rainbow colour roles in the server."""
    roles_map = {}
    for role_name, hex_color, _, _ in RAINBOW_SELF_ROLES:
        role = discord.utils.get(guild.roles, name=role_name)
        if role is None:
            role = await guild.create_role(
                name=role_name,
                colour=discord.Colour(hex_color),
                reason="GDR GALACTIC DIMENSION RIFTERS: Rainbow Self-Roles Setup",
            )
        roles_map[role_name] = role
    return roles_map


class RainbowColorButton(discord.ui.Button):
    def __init__(self, role_name: str, emoji: str, row: int):
        super().__init__(
            label=role_name,
            emoji=emoji,
            style=discord.ButtonStyle.secondary,
            custom_id=f"gdr_rainbow_role:{role_name.lower()}",
            row=row,
        )
        self.role_name = role_name

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            return

        if interaction.channel_id != SELF_ROLES_CHANNEL_ID:
            await interaction.response.send_message(
                f"Self-roles only work in <#{SELF_ROLES_CHANNEL_ID}>!",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_roles:
            await interaction.followup.send(
                "I'm missing the **Manage Roles** permission to update your color.",
                ephemeral=True,
            )
            return

        target_role = discord.utils.get(guild.roles, name=self.role_name)
        if target_role is None:
            await interaction.followup.send(
                f"The **{self.role_name}** role doesn't exist yet. Ask an admin to run `!selfroles` in <#{SELF_ROLES_CHANNEL_ID}>.",
                ephemeral=True,
            )
            return

        if target_role.position >= bot_member.top_role.position:
            await interaction.followup.send(
                f"I can't assign **{target_role.name}** because it is above or equal to my highest role.",
                ephemeral=True,
            )
            return

        try:
            # Clicking your active color toggles it off
            if target_role in member.roles:
                await member.remove_roles(
                    target_role,
                    reason="GDR Self-Role: toggled off rainbow color",
                )
                await interaction.followup.send(
                    f"Removed your {target_role.mention} colour role.",
                    ephemeral=True,
                )
                return

            # Swap out only any other rainbow colour role (never touch level/staff/other roles)
            other_rainbow_roles = [
                role
                for role in member.roles
                if role.name in RAINBOW_ROLE_NAMES
                and role.id != target_role.id
                and role.position < bot_member.top_role.position
            ]
            if other_rainbow_roles:
                await member.remove_roles(
                    *other_rainbow_roles,
                    reason=f"GDR Self-Role: switched rainbow color to {target_role.name}",
                )

            await member.add_roles(
                target_role,
                reason=f"GDR Self-Role: selected rainbow color {target_role.name}",
            )
            await interaction.followup.send(
                f"Equipped the {target_role.mention} colour role!",
                ephemeral=True,
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "I don't have permission to update your roles. Check my role hierarchy.",
                ephemeral=True,
            )
        except discord.HTTPException as e:
            await interaction.followup.send(
                f"Discord API error while updating your role: {e}",
                ephemeral=True,
            )


class ClearColorButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="Clear Color",
            emoji="✖️",
            style=discord.ButtonStyle.danger,
            custom_id="gdr_rainbow_role:clear",
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            return

        if interaction.channel_id != SELF_ROLES_CHANNEL_ID:
            await interaction.response.send_message(
                f"Self-roles only work in <#{SELF_ROLES_CHANNEL_ID}>!",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        bot_member = guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_roles:
            await interaction.followup.send(
                "I'm missing the **Manage Roles** permission to remove your color.",
                ephemeral=True,
            )
            return

        current_rainbow_roles = [
            role
            for role in member.roles
            if role.name in RAINBOW_ROLE_NAMES
            and role.position < bot_member.top_role.position
        ]
        if not current_rainbow_roles:
            await interaction.followup.send(
                "You don't currently have a rainbow colour role equipped.",
                ephemeral=True,
            )
            return

        try:
            await member.remove_roles(
                *current_rainbow_roles,
                reason="GDR Self-Role: cleared rainbow color",
            )
            await interaction.followup.send(
                "Cleared your rainbow colour role.",
                ephemeral=True,
            )
        except discord.HTTPException as e:
            await interaction.followup.send(
                f"Discord API error while clearing your role: {e}",
                ephemeral=True,
            )


class RainbowRoleView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        for role_name, _, emoji, row in RAINBOW_SELF_ROLES:
            self.add_item(RainbowColorButton(role_name, emoji, row))
        self.add_item(ClearColorButton())


# ------------------------------------------------------------------
# CLOUD BACKUP & AUTO-RESTORE (Survives Render Restarts / Redeploys)
# ------------------------------------------------------------------
async def get_backup_channel():
    if not BACKUP_CHANNEL_ID:
        return None
    channel = bot.get_channel(BACKUP_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(BACKUP_CHANNEL_ID)
        except Exception as e:
            print(f"[BACKUP WARNING] Could not access backup channel ({BACKUP_CHANNEL_ID}): {e}")
            return None
    return channel


async def restore_from_discord():
    """Load the latest backup snapshot from the Discord backup channel on startup."""
    channel = await get_backup_channel()
    if channel is None:
        print(
            "[BACKUP INFO] BACKUP_CHANNEL_ID is not set. Using local SQLite only. "
            "Set BACKUP_CHANNEL_ID to a private channel ID so data survives Render restarts."
        )
        return

    try:
        async for msg in channel.history(limit=25):
            if msg.author.id != bot.user.id:
                continue
            for attachment in msg.attachments:
                if attachment.filename == BACKUP_FILENAME:
                    raw = await attachment.read()
                    data = json.loads(raw.decode("utf-8"))
                    import_db_snapshot(data)
                    print(
                        f"[BACKUP] Restored {len(data.get('users', {}))} users and "
                        f"{len(data.get('member_roles', {}))} role records from Discord backup."
                    )
                    return
        print("[BACKUP INFO] No previous backup found in backup channel yet.")
    except Exception as e:
        print(f"[BACKUP ERROR] Failed to restore backup: {e}")


async def backup_to_discord(force: bool = False):
    """Upload a fresh database snapshot to the private backup channel."""
    global data_dirty
    if not force and not data_dirty:
        return False

    channel = await get_backup_channel()
    if channel is None:
        return False

    try:
        snapshot = export_db_snapshot()
        payload = json.dumps(snapshot, indent=2).encode("utf-8")
        backup_file = discord.File(io.BytesIO(payload), filename=BACKUP_FILENAME)
        timestamp_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        new_msg = await channel.send(
            content=(
                f"💾 **GDR Auto-Backup** • `{timestamp_str}` • "
                f"`{len(snapshot['users'])}` users | `{len(snapshot['member_roles'])}` role records"
            ),
            file=backup_file,
        )
        data_dirty = False

        # Clean up older backup messages so the backup channel stays tidy
        async for msg in channel.history(limit=20):
            if (
                msg.id != new_msg.id
                and msg.author.id == bot.user.id
                and any(att.filename == BACKUP_FILENAME for att in msg.attachments)
            ):
                try:
                    await msg.delete()
                except Exception:
                    pass
        return True
    except Exception as e:
        print(f"[BACKUP ERROR] Failed to upload backup: {e}")
        return False


# ------------------------------------------------------------------
# ROLE AUTO-ASSIGN (KEEP EXISTING ROLES)
# ------------------------------------------------------------------
async def sync_level_role(member: discord.Member, new_level: int):
    """Assign the matching milestone role without removing any existing roles."""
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

    try:
        if target_role not in member.roles:
            await member.add_roles(
                target_role,
                reason=f"GDR Level-Up: reached Level {new_level}",
            )
            updated_ids = set(get_saveable_role_ids(member))
            updated_ids.add(target_role.id)
            save_member_roles(guild.id, member.id, list(updated_ids))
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


async def announce_level_up(member: discord.Member, new_level: int, assign_role: bool = True):
    if assign_role:
        # Sync role first so the member receives their rank even if the log channel is unavailable
        await sync_level_role(member, new_level)

        # Save backup immediately on every level-up so progress is never lost
        await backup_to_discord(force=True)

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
# BACKGROUND TASKS: VOICE XP & AUTO-BACKUP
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


@tasks.loop(minutes=5)
async def auto_backup_loop():
    await backup_to_discord(force=False)


@auto_backup_loop.before_loop
async def before_auto_backup_loop():
    await bot.wait_until_ready()


# ------------------------------------------------------------------
# EVENTS
# ------------------------------------------------------------------
@bot.event
async def on_ready():
    global has_initialized
    init_db()

    if not has_initialized:
        # Register persistent rainbow self-role buttons so they work after restarts
        bot.add_view(RainbowRoleView())

        # 1. Restore saved levels and roles from Discord backup first
        await restore_from_discord()

        # 2. Seed saved roles for current server members who don't have a record yet
        seeded = 0
        for guild in bot.guilds:
            for member in guild.members:
                if member.bot:
                    continue
                if get_saved_member_roles(guild.id, member.id) is None:
                    role_ids = get_saveable_role_ids(member)
                    if role_ids:
                        save_member_roles(guild.id, member.id, role_ids)
                        seeded += 1
        if seeded:
            print(f"[SAVE] Seeded initial role records for {seeded} member(s).")

        has_initialized = True

    if not voice_xp_loop.is_running():
        voice_xp_loop.start()
    if not auto_backup_loop.is_running():
        auto_backup_loop.start()

    print(f"Logged in as {bot.user.name} | Galactic Dimension Rifter Leveling System Online")


@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    """Automatically save any role changes (including manually assigned roles)."""
    if after.bot or after.id in restoring_members:
        return
    if before.roles != after.roles:
        save_member_roles(after.guild.id, after.id, get_saveable_role_ids(after))


@bot.event
async def on_member_remove(member: discord.Member):
    """Save the member's roles when they leave so they can be restored if they return."""
    if member.bot:
        return
    role_ids = get_saveable_role_ids(member)
    if role_ids:
        save_member_roles(member.guild.id, member.id, role_ids)
    await backup_to_discord(force=True)


@bot.event
async def on_member_join(member: discord.Member):
    """Automatically restore saved roles and milestone rank when a member rejoins."""
    if member.bot:
        return

    guild = member.guild
    bot_member = guild.me
    if bot_member is None or not bot_member.guild_permissions.manage_roles:
        return

    saved_role_ids = get_saved_member_roles(guild.id, member.id) or []
    _, saved_level = get_user_data(member.id)

    roles_to_restore = []
    seen_ids = set()

    for rid in saved_role_ids:
        role = guild.get_role(rid)
        if (
            role is not None
            and not role.is_default()
            and not role.managed
            and role.position < bot_member.top_role.position
            and role not in member.roles
            and role.id not in seen_ids
        ):
            roles_to_restore.append(role)
            seen_ids.add(role.id)

    # Also ensure their earned level milestone role is included
    target_milestone = get_milestone_for_level(saved_level)
    if target_milestone is not None:
        milestone_role = discord.utils.get(guild.roles, name=MILESTONE_ROLES[target_milestone])
        if (
            milestone_role is not None
            and milestone_role.position < bot_member.top_role.position
            and milestone_role not in member.roles
            and milestone_role.id not in seen_ids
        ):
            roles_to_restore.append(milestone_role)
            seen_ids.add(milestone_role.id)

    if not roles_to_restore:
        return

    restoring_members.add(member.id)
    try:
        await member.add_roles(
            *roles_to_restore,
            reason="GDR Auto-Restore: restored saved roles on rejoin",
        )
    except discord.HTTPException:
        # Fallback: restore individually if any single role fails
        for role in roles_to_restore:
            try:
                await member.add_roles(
                    role,
                    reason="GDR Auto-Restore: restored saved role on rejoin",
                )
            except Exception:
                pass
    finally:
        restoring_members.discard(member.id)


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
    """Simulate a level-up announcement in multiverse-logs without assigning roles."""
    await announce_level_up(member, level, assign_role=False)
    await ctx.send(
        f"Simulated Level {level} popup (no role assigned) for {member.display_name} in <#{MULTIVERSE_LOGS_CHANNEL_ID}>.",
        delete_after=5,
    )


@bot.command()
@commands.has_permissions(administrator=True)
async def save(ctx: commands.Context):
    """Force an immediate backup of all player levels and saved roles."""
    for member in ctx.guild.members:
        if member.bot:
            continue
        role_ids = get_saveable_role_ids(member)
        if role_ids:
            save_member_roles(ctx.guild.id, member.id, role_ids)

    ok = await backup_to_discord(force=True)
    if ok:
        await ctx.send("Saved all player levels and roles to the backup channel.", delete_after=6)
    else:
        await ctx.send(
            "Saved locally to SQLite. Set `BACKUP_CHANNEL_ID` to enable automatic cloud backups across Render restarts.",
            delete_after=8,
        )


@bot.command(aliases=["colorroles", "rainbowroles"])
@commands.has_permissions(administrator=True)
async def selfroles(ctx: commands.Context):
    """Create the 7 rainbow colour roles (if missing) and post the self-role panel (roles channel only)."""
    if ctx.channel.id != SELF_ROLES_CHANNEL_ID:
        try:
            await ctx.message.delete()
        except Exception:
            pass
        await ctx.send(
            f"{ctx.author.mention}, please use `!selfroles` in <#{SELF_ROLES_CHANNEL_ID}>!",
            delete_after=6,
        )
        return

    bot_member = ctx.guild.me
    if bot_member is None or not bot_member.guild_permissions.manage_roles:
        await ctx.send("I need the **Manage Roles** permission to set up rainbow self-roles.")
        return

    try:
        roles_map = await ensure_rainbow_roles(ctx.guild)
    except discord.Forbidden:
        await ctx.send("I don't have permission to create roles. Check my **Manage Roles** permission.")
        return
    except discord.HTTPException as e:
        await ctx.send(f"Failed to create rainbow roles: {e}")
        return

    role_lines = "\n".join(
        f"{emoji} {roles_map[name].mention}"
        for name, _, emoji, _ in RAINBOW_SELF_ROLES
    )

    embed = discord.Embed(
        title="🌈 GDR GALACTIC DIMENSION RIFTERS • RAINBOW COLOURS",
        description=(
            "Choose your cosmic name colour below! Click any button to equip a colour, "
            "click your active colour again to remove it, or press **Clear Color**.\n\n"
            f"{role_lines}"
        ),
        color=0x7B2CBF,
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)
    embed.set_footer(text="GDR GALACTIC DIMENSION RIFTERS • Rainbow Self-Roles")

    await ctx.channel.send(embed=embed, view=RainbowRoleView())

    try:
        await ctx.message.delete()
    except Exception:
        pass


if __name__ == "__main__":
    keep_alive()
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise ValueError("Missing DISCORD_TOKEN environment variable in Render!")
    bot.run(token)
