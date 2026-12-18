Build a complete, production-ready, Spider-Man: Across the Spider-Verse-inspired Discord leveling bot in Python 3.11+ using `discord.py` 2.x, exclusively for my Discord server **GDR — Galactic Dimension Rifter's** (a gaming, anime, manga, gaming news, and tournament community).

Do NOT use placeholders, skipped logic, or TODOs. Write clean, fully working code and include step-by-step setup and deployment instructions.

## 1. Security, Exclusivity & Configuration
- **Never hardcode the bot token or database credentials.** Read them strictly from environment variables (with a `.env.example` and `.gitignore`):
  - `DISCORD_TOKEN` (os.getenv('DISCORD_TOKEN').)
  - `DATABASE_URL` (optional; PostgreSQL connection string for persistent cloud storage — automatically fall back to local `aiosqlite` if unset, and warn clearly in console logs that local files wipe on ephemeral hosts)
  - `GUILD_ID` = `[1581225360299917414]` (lock the bot exclusively to GDR: sync slash commands only to this guild and ignore all events/commands from any other server)
  - `PORT` (default `10000`)
- **Channels (centralized in a config dict/env overrides):**
  - `MULTIVERSE_LOGS_CHANNEL_ID = 1583218209480515706` — receives every full level-up animation, milestone breach sequence, and interactive celebration card.
  - `SECONDARY_CHANNEL_ID = 1582697485539745864` — `[FILL IN PURPOSE: e.g., general chat / rift-drop events / bot commands / level-up popups]`.
- **Single-repo / merge-friendly structure:** Write the code cleanly as a modular `commands.Cog` (e.g., `leveling.py`) plus a minimal `bot.py` entrypoint that loads it, AND include brief instructions for dropping it into an existing single-file `bot.py` (which already handles `!setup`, self-roles, tournament/news commands, and `#welcomes` GIFs) without breaking existing commands or `on_member_join` / `on_message` handlers (use `@commands.Cog.listener()`).
- Use `commands.hybrid_command` so every user and admin command works with both `/` slash commands and the `!` prefix.

## 2. Spider-Verse Role Ladder (Already Created on the Server)
Match and auto-assign these exact role names when members reach each level (with an optional dict mapping to role IDs if I switch later, and a `STACK_ROLES = False` toggle that swaps out the previous tier role when `False` or keeps all unlocked roles when `True`). Handle missing roles or role-hierarchy errors gracefully without crashing.

1. Level **1** — `Earth-616 Visitor` | Palette: classic comic crimson & deep blue | Aesthetic: crisp halftone entry, subtle dimensional ring
2. Level **5** — `Anomaly` | Palette: glitching cyan & electric magenta | Aesthetic: RGB chromatic aberration split, fractured Ben-Day dots, "ANOMALY DETECTED" badge
3. Level **15** — `Rift Jumper` | Palette: neon violet & bright teal | Aesthetic: glowing vortex portal ring, sharp comic speedlines
4. Level **30** — `Spider-Society Recruit` | Palette: futuristic cobalt & holographic orange (Nueva York vibe) | Aesthetic: geometric laser-web grid, gizmo scanlines
5. Level **50** — `Dimension Stabilizer` | Palette: radiant emerald & metallic gold | Aesthetic: precision harmonic rings, angled comic panels
6. Level **75** — `Multiverse Sentinel` | Palette: deep cosmic indigo, crimson & stark white | Aesthetic: starfield fracture, shattered prism shards
7. Level **100** — `Canon Keeper` | Palette: obsidian, molten gold & iridescent white | Aesthetic: mythic supernova rift, dramatic "CANON EVENT" stamp

## 3. Cinematic "Greatest Moment" Level-Up Animation & Popups
Make every level-up feel unforgettable using real Discord capabilities (no impossible client-side OS popups), while staying strictly within Discord rate limits:

### A. In `#multiverse-logs` (`1583218209480515706`)
- **Normal Levels:** Post a sharp, stylized embed with a dynamically generated **animated GIF** (`760x260`, 16–20 frames, ~16 FPS, palette-quantized and kept lightweight under ~4 MB) created in memory (`io.BytesIO`) using `Pillow` (and `numpy` if helpful):
  - Clean, crisp 2D comic-vector styling with bold, readable typography (never cluttered or blurry; bundle a clean fallback font path + instructions to drop in a bold comic/geometric `.ttf` font).
  - Animation beats: diagonal rift/portal wipe open → member's real circular/hexagonal Discord avatar snaps in with a brief RGB chromatic aberration glitch → bold `LEVEL UP` slam → `LVL X -> Y` transition → progress bar, earned boost badge, and current dimension palette/halftone dots.
- **Milestone Levels (1, 5, 15, 30, 50, 75, 100):** Run a dramatic **3-beat Dimension Breach reveal** by editing one message every ~1.3–1.5 seconds (rate-limit safe), then posting the upgraded **Milestone Splash GIF** featuring that tier's unique geometry, a `ROLE UNLOCKED: <Role Name>` banner, and custom comic-style flavor copy:
  - Beat 1: `[⚡ RIFT SIGNATURE DETECTED]` (mentioning the user)
  - Beat 2: `[🌀 OPENING PORTAL TO <TIER>...]` (progress bar / glitch aesthetic)
  - Beat 3: `[💥 DIMENSION BREACH CONFIRMED]` → reveals the full animated Milestone GIF + rich embed + unlocked perks.
- **Interactive Celebration Button:** Attach a button (`⚡ Congratulate / Stabilize Rift`) under each level-up embed in `#multiverse-logs`. Each other member can click it once per level-up to give themselves a small `+10 Rift Energy` bonus and increment a live counter on the embed (`e.g., 7 Rifters cheered!`), encouraging server-wide hype.

### B. Compact "Popup" in the Active Chat Channel
- In the channel where the user sent the level-up message (if different from `#multiverse-logs`), send a sleek, compact **Rift Arrival popup embed** (pings the user, shows old → new level, active boost, and any unlocked role) with a clickable **URL button (`🌌 Watch Portal Arrival`)** jumping straight to their animated card in `#multiverse-logs`.
- Auto-delete normal level popups after 25 seconds (configurable) to keep chat clean; keep milestone popups pinned-style (no auto-delete) so everyone sees them.

## 4. Addictive, Balanced Leveling Mechanics & Player Boosts
Call XP **Rift Energy (RE)**. Keep the progression curve centralized in a single `xp_required(level)` function tuned so Level 1 unlocks within a few messages (instant dopamine), Level 5 takes ~1–2 active days, and Level 100 feels genuinely prestigious even with boosts.

- **Message XP & Anti-Spam:** Award `15–25` random RE per valid message with a `45–60s` per-user cooldown. Ignore bots, commands, ignored channels, messages under 4 characters, and duplicate consecutive messages.
- **Level-Up Player Boosts (Rift Surges):**
  - Every normal level grants a **10-minute personal 1.5x Rift Surge** (refreshes/extends cleanly if already active).
  - Every milestone role grants a **personal 2x Rift Surge** (scaling from 30 min at Level 1 up to 24 hours at Level 100).
  - **Server-Wide Canon Surge:** Whenever *anyone* hits Level `15, 30, 50, 75, or 100`, automatically trigger a **server-wide 1.5x–2x Rift Surge** (15 min for 15/30/50, 30 min for 75, 60 min for 100) announced in `#multiverse-logs` so the entire server celebrates together.
  - **Passive Tier Multiplier:** Each unlocked role adds a subtle permanent bonus (e.g., `+0%, +5%, +10%, +15%, +20%, +25%, +35%` from Level 1 to 100).
- **Random Dimensional Glitch Crits:** `5%` chance on any XP-earning message to trigger a **3x Critical Glitch** (react subtly with `⚡` and grant bonus RE).
- **Random "Rift Tear" Mini-Events:** Every `45–80` valid messages in active channels (randomized threshold, configurable channel/cooldown), spawn an interactive **Dimensional Rift** embed with a `🌀 Stabilize Rift` button active for 25 seconds. The first player to click wins bonus RE + a 10-minute 1.5x personal surge, and the next 2–3 players get smaller runner-up RE so everyone participates.
- **Daily Gizmo Charge (`/daily`):** 24-hour cooldown claim with a **Dimensional Streak** (scales rewards up to Day 7+). Players at `Rift Jumper` (Level 15+) automatically get 1 **Streak Freeze** every 7 days.
- **Optional Voice Channel XP:** Award modest RE every 2 minutes to users in voice channels who are unmuted, undeafened, not in the AFK channel, and in a call with at least 2 non-bot users.
- **Custom Dimension Tag:** Unlocked at Level 5 (`Anomaly`), lets members set a fun Earth label (e.g., `Earth-1610`, `Earth-42`, validated for length/clean text) shown on their rank card and level-up GIF.

## 5. Commands (Hybrid `/` and `!`)
**Member commands:**
- `/rank [member]` — Generates a crisp custom Spider-Verse **Rank Card PNG** (avatar, current role & dimension palette, Earth tag, level, server rank `#`, XP progress bar, daily streak, and active boost indicator).
- `/leaderboard` — Interactive paginated leaderboard (Top 10 per page) with buttons to switch between **All-Time**, **Weekly** (auto-resets every Monday UTC), and **Streaks**.
- `/daily` — Claim daily Gizmo Charge and view streak.
- `/boosts` — View active personal boost, server-wide Canon Surge, passive role bonus, and expiration times using Discord dynamic timestamps (`<t:UNIX:R>`).
- `/dimensions` — Clean embed listing all 7 GDR roles, required levels, passive multipliers, and unlocks.
- `/dimension-tag <tag>` — Set or clear custom Earth tag (Level 5+).

**Admin-only commands** (require `Administrator` permission, with clean ephemeral error messages if unauthorized):
- `/testlevelup <level> [member]` — Previews the exact level-up animation, GIF, milestone 3-beat breach, and popup for any level (`1`–`100`) **without** changing the member's real XP, roles, or server boosts.
- `/xp <add|remove|set> <member> <amount>` — Adjust a member's Rift Energy and sync their level/roles automatically.
- `/setlevel <member> <level>` — Set a member's exact level and sync roles.
- `/startsurge <multiplier> <minutes>` — Manually start a server-wide XP surge (great for tournaments/events).
- `/riftdrop` — Manually spawn a Dimensional Rift mini-event in the current channel.
- `/levelconfig` — Inspect and toggle ignored channels, boost channels, role stacking, voice XP, and popup auto-delete duration (persisted in the database).

## 6. Performance & 24/7 Hosting (Render Free Tier Ready)
- **Non-blocking & low-RAM:** Run all `Pillow` GIF/PNG rendering inside `asyncio.to_thread` protected by an `asyncio.Semaphore(2)` so the Discord gateway heartbeat never freezes and memory stays safely under Render's **512 MB** free-tier cap. Cache downloaded avatars briefly in memory (with an LRU limit, e.g., 50 avatars) and fall back cleanly to a default avatar if a fetch fails.
- **Health-check server:** Start a lightweight async `aiohttp` web server on `0.0.0.0:$PORT` (default `10000`) responding `200 OK` on `/` and `/health` so Render stays healthy and an external uptime pinger (like UptimeRobot) can keep the service awake 24/7.
- **Persistent Database:** Design an async database abstraction layer using `asyncpg` when `DATABASE_URL` is set (ideal for free Supabase/Neon PostgreSQL on Render so restarts/redeploys never wipe levels) and `aiosqlite` locally. Auto-create all tables on startup and track weekly XP cleanly.
- **Resilience:** Include clean error handling, reconnect-safe background tasks (`discord.ext.tasks`), structured logging, and a `requirements.txt`.

## 7. Deliverables in Your Response
Provide:
1. Full file tree and exact `requirements.txt` and `.env.example`.
2. Complete, copy-pasteable code for every file (`bot.py`, `leveling.py`, `graphics.py`, `database.py` — keeping everything cleanly organized).
3. Exact instructions for: (a) required Discord Developer Portal settings & intents, (b) dragging the bot role above the 7 rank roles, (c) deploying 24/7 on Render + setting up a free persistent PostgreSQL `DATABASE_URL`, and (d) optionally merging this into an existing `bot.py`.
