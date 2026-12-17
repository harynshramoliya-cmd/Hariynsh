import discord
from discord.ext import commands, tasks
import sqlite3
import random
import os
import time
from threading import Thread
from flask import Flask

# ==========================================
# 🌐 24/7 KEEP-ALIVE WEB SERVER (For Render)
# ==========================================
app = Flask('')

@app.route('/')
def home():
    return "GDR Dimensional Watch Online // Status: STABILIZED"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

# ==========================================
# ⚙️ BOT & SERVER CONFIGURATION
# ==========================================
TOKEN = os.environ.get("DISCORD_TOKEN")  # Add this in Render Environment Variables

# Paste your actual Channel IDs here (replace the 0s)
ALERT_CHANNEL_ID = 1583218209480515706         # #╭・dimensional-alerts (where level-ups post)
GENERAL_CHAT_ID = 1582697485539745864           # Where Anomaly Drops spawn
HIGH_ENERGY_CHANNELS = [      # 1.5x XP Boost Zones (remove '#' and add comma after each ID)
    # 123456789012345678,
]

# Dark Spider-Verse Theme Colors (Hex)
COLOR_VOID = 0x1A002B         # Deep dark cosmic purple
COLOR_CYAN = 0x00F0FF         # Spider-Cyan / Hologram
COLOR_CRIMSON = 0xFF003C      # Anomaly Alert Red

# Dimensional Clearance Role Rewards (Level: Exact Role Name in Server)
ROLE_REWARDS = {
    1: "Earth-616 Visitor",
    5: "Anomaly",
    15: "Rift Jumper",
    30: "Spider-Society Recruit",
    50: "Dimension Stabilizer",
    75: "Multiverse Sentinel",
    100: "Canon Keeper"
}

# ==========================================
# 💾 SQLITE DATABASE SETUP
# ==========================================
conn = sqlite3.connect("gdr_levels.db")
cur = conn.cursor()
cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 0,
        last_msg REAL DEFAULT 0
    )
""")
conn.commit()

def xp_for_level(level: int) -> int:
    """XP required to reach the next level."""
    return 100 * (level + 1) ** 2

def get_user(user_id: int):
    cur.execute("SELECT xp, level, last_msg FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO users (user_id, xp, level, last_msg) VALUES (?, 0, 0, 0)", (user_id,))
        conn.commit()
        return (0, 0, 0)
    return row

def add_xp(user_id: int, amount: int):
    xp, level, last_msg = get_user(user_id)
    xp += amount
    leveled_up = False
    while xp >= xp_for_level(level):
        level += 1
        leveled_up = True
    cur.execute("UPDATE users SET xp = ?, level = ?, last_msg = ? WHERE user_id = ?",
                (xp, level, time.time(), user_id))
    conn.commit()
    return xp, level, leveled_up

# ==========================================
# 🤖 DISCORD BOT INITIALIZATION
# ==========================================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ==========================================
# ⚡ INTERACTIVE ANOMALY DROP (Auto-Deletes!)
# ==========================================
class AnomalyView(discord.ui.View):
    def __init__(self, xp_reward: int = 250):
        super().__init__(timeout=120)
        self.claimed = False
        self.xp_reward = xp_reward
        self.message = None  # Saves the message so we can delete it on timeout

    @discord.ui.button(label="STABILIZE RIFT (+250 XP)", style=discord.ButtonStyle.danger, emoji="🌀")
    async def stabilize(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.claimed:
            return await interaction.response.send_message(
                "`[DENIED]` Another Rifter already sealed this anomaly.", ephemeral=True
            )
        
        self.claimed = True
        self.stop()  # Cancels the timeout timer
        button.disabled = True
        button.label = "RIFT STABILIZED"
        button.style = discord.ButtonStyle.secondary

        xp, level, leveled_up = add_xp(interaction.user.id, self.xp_reward)

        embed = discord.Embed(
            title="⚡ [ANOMALY CONTAINED]",
            description=(
                f"**{interaction.user.mention}** sealed the dimensional tear before it collapsed!\n"
                f"> **Reward:** `+{self.xp_reward} XP` | **Current Level:** `{level}`\n"
                f"*(This alert will auto-delete in 10 seconds...)*"
            ),
            color=COLOR_CYAN
        )
        embed.set_footer(text="GDR Multiverse Defense System // Earth-928")
        
        # Update the message, wait 10 seconds, then delete it from General Chat
        await interaction.response.edit_message(embed=embed, view=self)
        await interaction.message.delete(delay=10)

        if leveled_up:
            await handle_level_up(interaction.guild, interaction.user, level)

    async def on_timeout(self):
        # If nobody clicked it in 2 minutes, delete it automatically
        if not self.claimed and self.message:
            try:
                await self.message.delete()
            except discord.NotFound:
                pass

# ==========================================
# 🚨 LEVEL-UP HANDLER & ROLE REWARDS
# ==========================================
async def handle_level_up(guild: discord.Guild, member: discord.Member, new_level: int):
    # 1. Assign Dimensional Clearance Role if eligible
    unlocked_role_name = None
    for lvl, role_name in ROLE_REWARDS.items():
        if new_level >= lvl:
            role = discord.utils.get(guild.roles, name=role_name)
            if role and role not in member.roles:
                try:
                    await member.add_roles(role, reason=f"Reached GDR Level {new_level}")
                    if lvl == new_level:
                        unlocked_role_name = role_name
                except discord.Forbidden:
                    pass

    # 2. Send Dimensional Jump Alert
    channel = guild.get_channel(ALERT_CHANNEL_ID)
    if channel:
        earth_num = random.choice([42, 65, 1610, 928, 138, 616, 50101])
        embed = discord.Embed(
            title=f"Dimensional Watch Alert // Earth-{earth_num}",
            description=(
                f"`WARNING:` {member.mention} just caused a localized spike in the multiverse "
                f"and reached **Dimension Level {new_level}**!\n\n"
                f"*Current Status: Stabilized. Goober recalibrated.*"
            ),
            color=COLOR_CYAN
        )
        if unlocked_role_name:
            embed.add_field(name="🔓 Clearance Upgraded", value=f"**`{unlocked_role_name}`**", inline=False)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text="GALACTIC DIMENSION RIFTER'S // MULTIVERSE LOGS")
        await channel.send(embed=embed)

# ==========================================
# 💬 XP GAIN ON MESSAGE (WITH 1.5x SECTORS)
# ==========================================
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or not message.guild:
        return

    xp, level, last_msg = get_user(message.author.id)
    now = time.time()

    # 45-second cooldown to prevent spam farming
    if now - last_msg >= 45:
        base_xp = random.randint(15, 25)
        if message.channel.id in HIGH_ENERGY_CHANNELS:
            base_xp = int(base_xp * 1.5)  # High-Energy Sector boost

        _, new_level, leveled_up = add_xp(message.author.id, base_xp)
        if leveled_up:
            await handle_level_up(message.guild, message.author, new_level)

    await bot.process_commands(message)

# ==========================================
# 🌌 SCHEDULED ANOMALY DROP (Every 90 mins)
# ==========================================
@tasks.loop(minutes=90)
async def spawn_anomaly():
    channel = bot.get_channel(GENERAL_CHAT_ID)
    if not channel:
        return
    earth = random.choice(["Earth-42", "Earth-928", "Earth-1610", "Earth-138"])
    embed = discord.Embed(
        title="🚨 [ANOMALY DETECTED]",
        description=(
            f"A rogue variant from **{earth}** is leaking collider energy into this sector.\n"
            f"Click the button below first to **seal the rift** and claim **`+250 XP`**!"
        ),
        color=COLOR_CRIMSON
    )
    embed.set_footer(text="Act fast — the rift closes in 2 minutes.")
    view = AnomalyView(xp_reward=250)
    view.message = await channel.send(embed=embed, view=view)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} // GDR Systems Online")
    if not spawn_anomaly.is_running():
        spawn_anomaly.start()

# ==========================================
# 📊 USER COMMANDS (!rank, !leaderboard, !trigger_anomaly)
# ==========================================
@bot.command(aliases=["lvl", "level"])
async def rank(ctx, member: discord.Member = None):
    target = member or ctx.author
    xp, level, _ = get_user(target.id)
    needed = xp_for_level(level)

    # Minimalist dark progress bar
    progress = min(int((xp / needed) * 10), 10)
    bar = "🟦" * progress + "⬛" * (10 - progress)

    # Find current clearance title
    clearance = "Unregistered Variant"
    for lvl, name in sorted(ROLE_REWARDS.items()):
        if level >= lvl:
            clearance = name

    embed = discord.Embed(
        title=f"Rifter Dossier // {target.display_name}",
        color=COLOR_VOID
    )
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.add_field(name="Dimension Level", value=f"`LVL {level}`", inline=True)
    embed.add_field(name="Clearance", value=f"`{clearance}`", inline=True)
    embed.add_field(name="Energy Signature", value=f"{bar} `{xp} / {needed} XP`", inline=False)
    embed.set_footer(text="Galactic Dimension Rifter's // Society Database")
    await ctx.send(embed=embed)

@bot.command(aliases=["lb", "top"])
async def leaderboard(ctx):
    cur.execute("SELECT user_id, level, xp FROM users ORDER BY xp DESC LIMIT 10")
    rows = cur.fetchall()

    desc = ""
    for idx, (uid, lvl, xp) in enumerate(rows, start=1):
        medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"`#{idx}`"
        desc += f"{medal} <@{uid}> — **LVL {lvl}** (`{xp} XP`)\n"

    embed = discord.Embed(
        title="⚡ Top Dimension Rifters",
        description=desc or "No anomalies recorded yet.",
        color=COLOR_CYAN
    )
    embed.set_footer(text="GDR Multiverse Leaderboard")
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def trigger_anomaly(ctx):
    """Admin command to test an Anomaly Drop immediately."""
    try:
        await ctx.message.delete()  # Cleans up your !trigger_anomaly command
    except discord.Forbidden:
        pass

    embed = discord.Embed(
        title="🚨 [ANOMALY DETECTED]",
        description="A rogue variant from **Earth-928** is leaking energy!\nClick below to seal the rift and gain **`+250 XP`**!",
        color=COLOR_CRIMSON
    )
    view = AnomalyView(xp_reward=250)
    view.message = await ctx.send(embed=embed, view=view)
@bot.command()
@commands.has_permissions(administrator=True)
async def test_alert(ctx, level: int = 15):
    """Admin command to preview the Dimensional Jump Alert in your logs channel."""
    await handle_level_up(ctx.guild, ctx.author, level)
    await ctx.send(f"`[TEST SENT]` Check <#{ALERT_CHANNEL_ID}> to preview the Level {level} alert!", delete_after=5)
  
# ==========================================
# 🚀 LAUNCH
# ==========================================
keep_alive()
bot.run(TOKEN)
  
