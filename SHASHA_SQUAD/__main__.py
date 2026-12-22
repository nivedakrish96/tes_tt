import asyncio
import importlib
import math
import sys
import time
from datetime import datetime, timedelta

from pyrogram import idle
from pyrogram.errors import FloodWait as PyroFloodWait

from SHASHA_SQUAD import LOGGER, app
from SHASHA_SQUAD.misc import sudo
from SHASHA_SQUAD.plugins import ALL_MODULES
from SHASHA_SQUAD.utils.database import get_banned_users, get_gbanned
from config import BANNED_USERS

from keep_alive import keep_alive  # starts Flask server + self-ping

# Big banner shown after startup (raw string, so the backslashes are safe)
START_BANNER = r"""
╔═════ஜ۩۞۩ஜ════╗
  ♨️ 𝗠𝗔𝗗𝗘 𝗕𝗬 ♨️
╚═════ஜ۩۞۩ஜ════╝


  ___ ______________   _____ __________________________________________   ________________
 /   |   \_   _____/  /  _  \______   \__    ___/\______   \_   _____/  /  _  \__    ___/
/    ~    \    __)_  /  /_\  \|       _/ |    |    |    |  _/|    __)_  /  /_\  \|    |   
\    Y    /        \/    |    \    |   \ |    |    |    |   \|        \/    |    \    |   
 \___|_  /_______  /\____|__  /____|_  / |____|    |______  /_______  /\____|__  /____|   
       \/        \/         \/       \/                   \/        \/         \/         """

# Short banner shown on shutdown
STOP_BANNER = (
    "╔═════ஜ۩۞۩ஜ════╗\n"
    "  ♨️𝗠𝗔𝗗𝗘 𝗕𝗬 𝗩𝗜𝗣 𝗕𝗢𝗬♨️\n"
    "╚═════ஜ۩۞۩ஜ════╝"
)


def format_wait(seconds) -> str:
    """Convert seconds into a readable minutes (or hours + minutes) string."""
    seconds = int(seconds)
    minutes = math.ceil(seconds / 60)
    if minutes >= 60:
        hours, mins = divmod(minutes, 60)
        return f"{hours} hr {mins} min"
    return f"{minutes} min"


def _flood_seconds(e) -> int:
    """Get the wait time (in seconds) from a Pyrogram FloodWait."""
    for attr in ("seconds", "value", "x"):
        val = getattr(e, attr, None)
        if val is not None:
            try:
                return int(val)
            except (TypeError, ValueError):
                continue
    return 0


async def run_with_flood_wait(func, *args, name="operation", **kwargs):
    """
    Run an async call. If Telegram raises a FloodWait, sleep for the required
    time inside the running process and retry, instead of crashing/restarting
    (restarting only triggers more login requests and extends the limit).
    """
    while True:
        try:
            return await func(*args, **kwargs)
        except PyroFloodWait as e:
            wait = _flood_seconds(e) + 5

        end_time = time.time() + wait
        ends_at = (datetime.now() + timedelta(seconds=wait)).strftime("%H:%M:%S")

        LOGGER("SHASHA_SQUAD").warning(
            f"FloodWait on {name}: {format_wait(wait)} remaining "
            f"(will retry at {ends_at}, no restart)."
        )

        # Live countdown: log the remaining minutes every minute
        while True:
            remaining = end_time - time.time()
            if remaining <= 0:
                break
            await asyncio.sleep(min(60, remaining))
            remaining = end_time - time.time()
            if remaining > 0:
                LOGGER("SHASHA_SQUAD").warning(
                    f"FloodWait on {name}: {format_wait(remaining)} remaining..."
                )

        LOGGER("SHASHA_SQUAD").info(
            f"FloodWait on {name} is over, retrying now."
        )


async def init_bot():
    await sudo()

    try:
        gb = await get_gbanned()
        for u in gb:
            BANNED_USERS.add(u)

        ban = await get_banned_users()
        for u in ban:
            BANNED_USERS.add(u)
    except Exception:
        pass

    await run_with_flood_wait(app.start, name="Pyrogram app start")

    # Load all modules safely
    for all_module in ALL_MODULES:
        importlib.import_module("SHASHA_SQUAD.plugins" + all_module)

    LOGGER("SHASHA_SQUAD.plugins").info("𝐀𝐥𝐥 𝐅𝐞𝐚𝐭𝐮𝐫𝐞𝐬 𝐋𝐨𝐚𝐝𝐞𝐝🥳...")

    LOGGER("SHASHA_SQUAD").info(START_BANNER)


async def main():
    # The bot account is the only Telegram client (bot-token login).
    await init_bot()

    # Idle keeps the loop active
    await idle()

    # Clean shutdown
    await app.stop()

    LOGGER("SHASHA_SQUAD").info(STOP_BANNER)


if __name__ == "__main__":
    keep_alive()  # Flask server + self-ping run in background daemon threads

    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        LOGGER("SHASHA_SQUAD").info("Stopped manually.")
    except PyroFloodWait as e:
        # Safety net: normally handled inside run_with_flood_wait
        LOGGER("SHASHA_SQUAD").error(
            f"FloodWait: {format_wait(_flood_seconds(e))} required. Not restarting."
        )
    except Exception as e:
        # Exit with an error code so Render restarts the service automatically
        LOGGER("SHASHA_SQUAD").exception(f"Fatal error, exiting for restart: {e}")
        sys.exit(1)
