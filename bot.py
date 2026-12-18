import datetime
import discord
from discord.ext import commands

# ======================================================================
# CONFIGURATION
# ======================================================================
BOT_TOKEN = "MTU4Mjc1MjIyMDkwMDc1NzUwNg.GrKiMB.jTbrwUIA2oEnFzvWxpURZya2kMvgss4J6Z_BIA"
ALERT_CHANNEL_ID = 1582697485539745864   # Channel for Level 1, 5, 15, 30, 50, 75 & 100 alerts
GENERAL_CHAT_ID = 1583218209480515706    # General chat channel ID (gets pinged on Level 100 too)

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


async def get_target_channel(channel_id: int, guild: discord.Guild | None = None):
    if not channel_id:
        return None
    channel = bot.get_channel(channel_id)
    if channel is None and guild is not None:
        channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            return None
    return channel if isinstance(channel, discord.abc.Messageable) else None


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name} | Galactic Dimension Rifter Leveling System Online")
    print(f"ALERT_CHANNEL_ID = {ALERT_CHANNEL_ID} | GENERAL_CHAT_ID = {GENERAL_CHAT_ID}")


def build_level_up_payload(member: discord.Member, new_level: int):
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
            color=0x161822,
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
            description=f"Steady momentum, {member.mention}! You have locked into orbit at **Level 5**.",
            color=0x1B263B,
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
            color=0x1F2041,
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
            color=0x231942,
            timestamp=now,
        )
        embed.set_author(name=f"{member.display_name} • Vanguard", icon_url=avatar_url)
        embed.add_field(name="Perk Unlocked", value="Vanguard Role & Priority Media Perms.", inline=True)
        embed.add_field(name="Next Milestone", value="Level 50 (Rift Threshold)", inline=True)
        embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text="GDR • Dark-Theme Tier IV")
        return None, embed

    # ------------------------------------------------------------------
    # LEVEL 50: FIRST DIMENSION BREAK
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
            color=0x140F2D,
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
            color=0x7B2CBF,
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
    # LEVEL 100: OMEGA EVENT + SERVER-SHAKING @EVERYONE PING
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
            color=0xFF1E42,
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


async def send_level_announcement(member: discord.Member, new_level: int, guild: discord.Guild | None = None) -> bool:
    ping_content, embed = build_level_up_payload(member, new_level)
    if embed is None:
        return False

    alert_channel = await get_target_channel(ALERT_CHANNEL_ID, guild or member.guild)
    general_channel = await get_target_channel(GENERAL_CHAT_ID, guild or member.guild)

    allowed_mentions = discord.AllowedMentions(
        everyone=(new_level == 100),
        users=True,
        roles=False,
    )

    sent = False
    if alert_channel is not None:
        await alert_channel.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)
        sent = True

    # Also blast general chat on Level 100 (if set and different from alert channel)
    if new_level == 100 and general_channel is not None and general_channel.id != ALERT_CHANNEL_ID:
        await general_channel.send(content=ping_content, embed=embed, allowed_mentions=allowed_mentions)
        sent = True

    return sent


async def handle_level_up(message: discord.Message, member: discord.Member, new_level: int):
    await send_level_announcement(member, new_level, guild=message.guild)


@bot.command()
@commands.has_permissions(administrator=True)
async def testlevel(ctx: commands.Context, member: discord.Member, level: int):
    """Test a milestone: !testlevel @user 15 (supports 1, 5, 15, 30, 50, 75, 100)."""
    ping_content, embed = build_level_up_payload(member, level)
    if embed is None:
        await ctx.send("Supported milestone levels: **1, 5, 15, 30, 50, 75, 100**.", delete_after=8)
        return

    if ALERT_CHANNEL_ID == 0:
        await ctx.send("❌ Replace `ALERT_CHANNEL_ID = 0` at the top of the file with your channel ID.", delete_after=8)
        return

    sent = await send_level_announcement(member, level, guild=ctx.guild)
    if not sent:
        await ctx.send("❌ Could not send to `ALERT_CHANNEL_ID`. Check the ID and bot permissions.", delete_after=8)
        return

    await ctx.send(f"✅ Simulated Level {level} for {member.display_name}.", delete_after=5)


# bot.run(BOT_TOKEN)
