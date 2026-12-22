# SHASHA_SQUAD/plugins/bot/start.py
from time import time
import asyncio
import json
import os
import random

from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import config
from config import (
    ADMINS_ID,
    BANNED_USERS,
    SHASHA_PICS,
)
from SHASHA_SQUAD import app
from SHASHA_SQUAD.utils import bot_up_time
from SHASHA_SQUAD.plugins.sudo.sudoers import sudoers_list
from SHASHA_SQUAD.utils.database import (
    add_served_chat,
    add_served_user,
    blacklisted_chats,
    get_lang,
    is_banned_user,
)
from SHASHA_SQUAD.utils.decorators.language import LanguageStart
from SHASHA_SQUAD.utils.inline import private_panel, start_panel
from strings import get_string

from pyrogram.errors import MessageNotModified

# ─── Animation module (separated) ────────────────────────────────────────────
from SHASHA_SQUAD.plugins.bot.start_anim import (
    run_start_animation,
)

# ══════════════════════════════════════════════════════════════════════════════
#  START ANIMATION TOGGLE
#  Controlled at runtime with /startanim or /startanimation (ADMINS_ID only).
#  State is saved to a small JSON file so it survives bot restarts.
#  DEFAULT_START_ANIMATION = state used when the file doesn't exist yet.
# ══════════════════════════════════════════════════════════════════════════════
DEFAULT_START_ANIMATION = False
_ANIM_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start_anim_state.json")


_anim_cache = None  # loaded once, then served from memory (no disk read per /start)


def is_start_anim_on() -> bool:
    global _anim_cache
    if _anim_cache is None:
        try:
            with open(_ANIM_STATE_FILE, "r", encoding="utf-8") as f:
                _anim_cache = bool(json.load(f).get("enabled", DEFAULT_START_ANIMATION))
        except Exception:
            _anim_cache = DEFAULT_START_ANIMATION
    return _anim_cache


def set_start_anim(enabled: bool) -> None:
    global _anim_cache
    _anim_cache = bool(enabled)
    try:
        with open(_ANIM_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"enabled": bool(enabled)}, f)
    except Exception as e:
        print("START ANIM STATE SAVE ERROR:", e)

# ══════════════════════════════════════════════════════════════════════════════
#  SPEED HELPERS
#  1) Telegram file_id cache: the start image is downloaded/uploaded only on the
#     FIRST /start. After that Telegram reuses its own copy (near-instant).
#  2) DB writes run in background so they never delay the reply.
# ══════════════════════════════════════════════════════════════════════════════
_photo_file_ids: dict = {}  # {image_url_or_path: telegram_file_id}


async def fast_reply_photo(message: Message, photo_src, caption: str, reply_markup):
    cached = _photo_file_ids.get(photo_src)
    if cached:
        try:
            return await message.reply_photo(
                photo=cached, caption=caption, reply_markup=reply_markup
            )
        except Exception:
            _photo_file_ids.pop(photo_src, None)  # stale id -> fall back below

    sent = await message.reply_photo(
        photo=photo_src, caption=caption, reply_markup=reply_markup
    )
    try:
        if sent and sent.photo:
            _photo_file_ids[photo_src] = sent.photo.file_id
    except Exception:
        pass
    return sent


async def _bg_run_start_animation(message: Message) -> None:
    try:
        await run_start_animation(message)
    except Exception as e:
        print("start animation error:", e)


async def _bg_add_served_user(user_id: int) -> None:
    try:
        await add_served_user(user_id)
    except Exception as e:
        print("add_served_user error:", e)


# ══════════════════════════════════════════════════════════════════════════════
#  ANTI-SPAM
# ══════════════════════════════════════════════════════════════════════════════
user_last_message_time: dict = {}
user_command_count:     dict = {}
SPAM_THRESHOLD      = 2
SPAM_WINDOW_SECONDS = 5

# ══════════════════════════════════════════════════════════════════════════════
#  /start — PRIVATE
# ══════════════════════════════════════════════════════════════════════════════
@app.on_message(filters.command(["start"]) & filters.private & ~BANNED_USERS)
@LanguageStart
async def start_pm(client, message: Message, _):
    bot_mention  = app.mention
    user_mention = message.from_user.mention

    try:
        caption = _["start_2"].format(user_mention, bot_mention)
    except Exception:
        caption = f"Hello {user_mention}\n\nI am {bot_mention}"

    # ── Anti-spam ─────────────────────────────────────────────────────────────
    user_id      = message.from_user.id
    current_time = time()
    last_time    = user_last_message_time.get(user_id, 0)

    if current_time - last_time < SPAM_WINDOW_SECONDS:
        user_last_message_time[user_id] = current_time
        user_command_count[user_id]     = user_command_count.get(user_id, 0) + 1
        if user_command_count[user_id] > SPAM_THRESHOLD:
            hu = await message.reply_text(
                f"**{user_mention} ᴘʟᴇᴀsᴇ ᴅᴏɴᴛ sᴘᴀᴍ, ᴛʀʏ ᴀɢᴀɪɴ ᴀғᴛᴇʀ 5 sᴇᴄ**"
            )
            await asyncio.sleep(3)
            await hu.delete()
            return
    else:
        user_command_count[user_id]     = 1
        user_last_message_time[user_id] = current_time

    asyncio.create_task(_bg_add_served_user(user_id))  # don't block the reply

    # ── /start param handlers ─────────────────────────────────────────────────
    if len(message.text.split()) > 1:
        name = message.text.split(None, 1)[1]

        if name.startswith("help"):
            # imported lazily: help.py loads every plugin module when imported
            from SHASHA_SQUAD.plugins.bot.help import main_menu_kb

            keyboard = main_menu_kb(_)
            return await message.reply_photo(
                photo=config.START_IMG_URL,
                caption=_["help_1"].format(config.SUPPORT_CHAT),
                reply_markup=keyboard,
            )

        if name.startswith("sud"):
            await sudoers_list(client=client, message=message, _=_)
            return

    # ── Normal start flow ─────────────────────────────────────────────────────
    # Ensure app.username is populated before private_panel() builds buttons
    try:
        if not app.username:
            await app.get_me()
    except Exception:
        pass

    # Animation FIRST (sticker + effect + ding dong + starting text), then the
    # welcome message. Toggle with /startanim on|off (ADMINS_ID only).
    # When OFF, the welcome message is sent instantly.
    if is_start_anim_on():
        try:
            await run_start_animation(message)
        except Exception as e:
            print("start animation error:", e)  # never block the welcome

    # Final welcome photo
    out = private_panel(_)
    await fast_reply_photo(
        message,
        config.START_IMG_URL,
        caption,
        InlineKeyboardMarkup(out),
    )


# ══════════════════════════════════════════════════════════════════════════════
#  /start — GROUP
# ══════════════════════════════════════════════════════════════════════════════
@app.on_message(filters.command(["start"]) & filters.group & ~BANNED_USERS)
@LanguageStart
async def start_gp(client, message: Message, _):
    out    = start_panel(_)
    BOT_UP = await bot_up_time()
    await fast_reply_photo(
        message,
        config.START_IMG_URL,
        _["start_1"].format(app.mention, BOT_UP),
        InlineKeyboardMarkup(out),
    )
    await add_served_chat(message.chat.id)


# ══════════════════════════════════════════════════════════════════════════════
#  WELCOME HANDLER (new chat members)
# ══════════════════════════════════════════════════════════════════════════════
@app.on_message(filters.new_chat_members, group=-1)
async def welcome(client, message: Message):
    for member in message.new_chat_members:
        try:
            language = await get_lang(message.chat.id)
            _ = get_string(language)

            # 🔴 Ban check
            if await is_banned_user(member.id):
                try:
                    await message.chat.ban_member(member.id)
                except Exception:
                    pass

            # ✅ BOT ADDED
            if member.id == app.id:

                # ❌ Not supergroup
                if message.chat.type != ChatType.SUPERGROUP:
                    await message.reply_text(_["start_4"])
                    await app.leave_chat(message.chat.id)
                    return

                # ❌ Blacklisted
                if message.chat.id in await blacklisted_chats():
                    await message.reply_text(
                        _["start_5"].format(
                            app.mention,
                            f"https://t.me/{app.username}?start=sudolist",
                            config.SUPPORT_CHAT,
                        ),
                        disable_web_page_preview=True,
                    )
                    await app.leave_chat(message.chat.id)
                    return

                await add_served_chat(message.chat.id)

                # 🎉 Welcome UI
                await message.reply_photo(
                    random.choice(SHASHA_PICS),
                    caption=_["start_3"].format(
                        message.from_user.first_name,
                        app.mention,
                        message.chat.title,
                        app.mention,
                    ),
                    reply_markup=InlineKeyboardMarkup(start_panel(_)),
                )
                await message.stop_propagation()

        except Exception as ex:
            print("WELCOME ERROR:", ex)


# ══════════════════════════════════════════════════════════════════════════════
#  /startanim | /startanimation  [on|off]  — ADMINS_ID ONLY
# ══════════════════════════════════════════════════════════════════════════════
def _is_admin(user) -> bool:
    return bool(user) and user.id in ADMINS_ID


def _anim_panel_text() -> str:
    status = "🟢 ᴏɴ" if is_start_anim_on() else "🔴 ᴏғғ"
    return (
        "🎬 **sᴛᴀʀᴛ ᴀɴɪᴍᴀᴛɪᴏɴ sᴇᴛᴛɪɴɢs**\n\n"
        f"ᴄᴜʀʀᴇɴᴛ sᴛᴀᴛᴜs : {status}\n\n"
        "ᴜsᴇ ᴛʜᴇ ʙᴜᴛᴛᴏɴs ʙᴇʟᴏᴡ ᴏʀ `/startanim on` / `/startanim off`"
    )


def _anim_panel_buttons() -> InlineKeyboardMarkup:
    on = is_start_anim_on()
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=("✅ ᴏɴ" if on else "🟢 ᴏɴ"),
                callback_data="startanim_on",
            ),
            InlineKeyboardButton(
                text=("✅ ᴏғғ" if not on else "🔴 ᴏғғ"),
                callback_data="startanim_off",
            ),
        ],
        [
            InlineKeyboardButton(text="🔄 ʀᴇғʀᴇsʜ", callback_data="startanim_refresh"),
            InlineKeyboardButton(text="🗑 ᴄʟᴏsᴇ", callback_data="startanim_close"),
        ],
    ])


@app.on_message(
    filters.command(["startanim", "startanimation"]) & ~BANNED_USERS
)
async def startanim_cmd(client, message: Message):
    if not _is_admin(message.from_user):
        return await message.reply_text("❌ **ᴏɴʟʏ ᴀᴅᴍɪɴs ᴄᴀɴ ᴜsᴇ ᴛʜɪs ᴄᴏᴍᴍᴀɴᴅ.**")

    # /startanim on | off
    if len(message.command) > 1:
        arg = message.command[1].lower()
        if arg in ("on", "enable", "true", "1"):
            set_start_anim(True)
        elif arg in ("off", "disable", "false", "0"):
            set_start_anim(False)
        else:
            return await message.reply_text(
                "⚠️ **ᴜsᴀɢᴇ:** `/startanim on` ᴏʀ `/startanim off`",
                reply_markup=_anim_panel_buttons(),
            )

    await message.reply_text(
        _anim_panel_text(),
        reply_markup=_anim_panel_buttons(),
    )


@app.on_callback_query(filters.regex(r"^startanim_(on|off|refresh|close)$"))
async def startanim_cb(client, query: CallbackQuery):
    if not _is_admin(query.from_user):
        return await query.answer("❌ Only admins can use this.", show_alert=True)

    action = query.data.split("_", 1)[1]

    if action == "close":
        await query.answer()
        try:
            await query.message.delete()
        except Exception:
            pass
        return

    if action == "on":
        set_start_anim(True)
        await query.answer("Start animation: ON ✅")
    elif action == "off":
        set_start_anim(False)
        await query.answer("Start animation: OFF ❌")
    else:
        await query.answer("Refreshed 🔄")

    try:
        await query.message.edit_text(
            _anim_panel_text(),
            reply_markup=_anim_panel_buttons(),
        )
    except MessageNotModified:
        pass
    except Exception as e:
        print("STARTANIM CB ERROR:", e)
