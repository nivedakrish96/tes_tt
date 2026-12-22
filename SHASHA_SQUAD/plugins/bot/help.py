import importlib
import os
import re
from collections import defaultdict
from html import escape
from typing import Dict, List, Union

from pyrogram import filters, types
from pyrogram.enums import ParseMode
from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    CallbackQuery,
)

from SHASHA_SQUAD import app
from SHASHA_SQUAD.utils.database import get_lang
from SHASHA_SQUAD.utils.decorators.language import LanguageStart, languageCB
from strings import get_string

from config import BANNED_USERS, START_IMG_URL, SUPPORT_CHAT, SUPPORT_CHANNEL
from SHASHA_SQUAD.misc import SUDOERS


# ----------------------------------------------------
# HELPER: colored buttons (Primary / Success / Danger)
# Falls back to a normal button if the library has no `style` support
# (needs Kurigram or another fork with Bot API 9.4 support)
# ----------------------------------------------------
try:
    from pyrogram.enums import ButtonStyle
except ImportError:
    ButtonStyle = None


def btn(text: str, callback_data: str, style: str = None):
    """style: 'PRIMARY' (blue) | 'SUCCESS' (green) | 'DANGER' (red) | None"""
    if style and ButtonStyle is not None and hasattr(ButtonStyle, style):
        try:
            return InlineKeyboardButton(
                text=text,
                callback_data=callback_data,
                style=getattr(ButtonStyle, style),
            )
        except TypeError:
            pass  # library doesn't support `style`
    return InlineKeyboardButton(text=text, callback_data=callback_data)


# ----------------------------------------------------
# HELPER: ensure _ is a dict
# ----------------------------------------------------
def safe_lang(lang):
    if isinstance(lang, dict):
        return lang
    try:
        return get_string(lang)
    except Exception:
        return get_string("en")


# ----------------------------------------------------
# HELPER: make arbitrary help text safe for Telegram HTML
#
# Keeps real formatting tags (<b>, <code>, <a href=...>, <emoji id=...> ...)
# but escapes placeholders such as <emoji>, <sticker_id>, <user>, etc.
# which would otherwise crash Pyrogram's HTML parser.
# ----------------------------------------------------
_ALLOWED_TAG = re.compile(
    r"""(
        </?(?:b|i|u|s|em|strong|ins|del|strike|code|pre|a|blockquote|spoiler|tg-spoiler)
            (?:\s[^<>]*)?>
      | <emoji\s+id\s*=\s*["']?\d+["']?\s*>
      | </emoji>
      | <tg-emoji\s+emoji-id\s*=\s*["']?\d+["']?\s*>
      | </tg-emoji>
    )""",
    re.IGNORECASE | re.VERBOSE,
)


def safe_html(text: str) -> str:
    parts = _ALLOWED_TAG.split(text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)  # a legit tag, keep as-is
        else:
            out.append(part.replace("<", "&lt;").replace(">", "&gt;"))
    return "".join(out)


# ----------------------------------------------------
# HELPER: edit text with link preview disabled
# (works on both old and new Pyrogram versions)
# ----------------------------------------------------
async def edit_no_preview(message: Message, text: str, reply_markup=None):
    try:
        await message.edit_text(
            text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
            link_preview_options=types.LinkPreviewOptions(is_disabled=True),
        )
    except TypeError as e:
        # Only fall back if the argument itself is unsupported.
        # Any other TypeError is a real bug and must not be masked.
        if "link_preview_options" not in str(e):
            raise
        await message.edit_text(
            text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )


# ----------------------------------------------------
# GLOBAL STORES
# ----------------------------------------------------
HELP_MENUS: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))

PLUGINS_PATH = "SHASHA_SQUAD/plugins"


# ----------------------------------------------------
# LOAD MODULE HELPS
# ----------------------------------------------------
def load_module_helps():
    for root, _, files in os.walk(PLUGINS_PATH):
        for file in files:
            if not file.endswith(".py") or file.startswith("_"):
                continue

            module_path = (
                os.path.join(root, file)
                .replace("/", ".")
                .replace("\\", ".")
                .replace(".py", "")
            )

            try:
                module = importlib.import_module(module_path)
            except Exception:
                continue

            menu = getattr(module, "__menu__", None)
            mod_name = getattr(module, "__mod_name__", None)
            help_text = getattr(module, "__help__", None)

            if not (menu and mod_name and help_text):
                continue

            HELP_MENUS[menu][mod_name].append(help_text.strip())


load_module_helps()


# ----------------------------------------------------
# KEYBOARDS
# ----------------------------------------------------
# Main menu row colors: row1 green, row2 red, row3 blue, row4 red
MAIN_ROW_STYLES = ["SUCCESS", "DANGER", "PRIMARY", "DANGER"]


def main_menu_kb(_):
    """Main menu: buttons arranged as 2,1,2,1,... per row
    Row 1 -> SUCCESS (green)
    Row 2 -> DANGER  (red)
    Row 3 -> PRIMARY (blue)
    Row 4 -> DANGER  (red)
    (pattern repeats if there are more rows)
    """
    buttons = []
    row = []
    menu_keys = sorted(HELP_MENUS.keys())

    for idx, menu_key in enumerate(menu_keys):
        # len(buttons) is the index of the row currently being built
        style = MAIN_ROW_STYLES[len(buttons) % len(MAIN_ROW_STYLES)]
        row.append(btn(_[menu_key], f"help_menu {menu_key}", style))

        # Close the row in the 2,1,2,1 pattern
        if idx % 3 in (1, 2):
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    return InlineKeyboardMarkup(buttons)


def module_menu_kb(menu_key, page, total_pages, _):
    """Submenu: 9 modules per page, rows [3,3,2,1] + navigation
    Row 1 & 2 -> SUCCESS (green)
    Row 3 & 4 -> PRIMARY (blue)
    Back / Next -> DANGER (red)
    """
    mod_keys = sorted(HELP_MENUS[menu_key].keys())
    start = page * 9
    page_mods = mod_keys[start:start + 9]

    row_lengths = [3, 3, 2, 1]
    row_styles = ["SUCCESS", "SUCCESS", "PRIMARY", "PRIMARY"]

    buttons = []
    idx = 0
    for length, style in zip(row_lengths, row_styles):
        if idx >= len(page_mods):
            break
        row_btns = []
        for _j in range(length):
            if idx < len(page_mods):
                mod_key = page_mods[idx]
                row_btns.append(
                    btn(
                        _[mod_key],
                        f"help_mod {menu_key}|{mod_key}",
                        style,
                    )
                )
                idx += 1
        if row_btns:
            buttons.append(row_btns)

    # Navigation row: Back and Next are both DANGER (red)
    # (Back on first page goes to main menu)
    nav_btns = []
    if page > 0:
        nav_btns.append(
            btn(_["BACK_BUTTON"], f"help_menu {menu_key} {page-1}", "DANGER")
        )
    else:
        nav_btns.append(
            btn(_["BACK_BUTTON"], "settings_back_helper", "DANGER")
        )

    if page < total_pages - 1:
        nav_btns.append(
            btn(_["NEXT_BUTTON"], f"help_menu {menu_key} {page+1}", "DANGER")
        )

    buttons.append(nav_btns)

    return InlineKeyboardMarkup(buttons)


# ----------------------------------------------------
# PRIVATE HELP (MAIN MENU)
# ----------------------------------------------------
@app.on_message(filters.command(["help"]) & filters.private & ~BANNED_USERS)
@app.on_callback_query(filters.regex("settings_back_helper") & ~BANNED_USERS)
async def helper_private(
    client: app, update: Union[types.Message, types.CallbackQuery]
):
    is_callback = isinstance(update, types.CallbackQuery)

    if is_callback:
        try:
            await update.answer()
        except Exception:
            pass

        chat_id = update.message.chat.id
        language = await get_lang(chat_id)
        _ = get_string(language)

        await update.message.edit_text(
            _["help_1"],
            reply_markup=main_menu_kb(_),
        )
    else:
        try:
            await update.delete()
        except Exception:
            pass

        language = await get_lang(update.chat.id)
        _ = get_string(language)

        await update.reply_photo(
            photo=START_IMG_URL,
            caption=_["help_1"],
            reply_markup=main_menu_kb(_),
        )


# ----------------------------------------------------
# GROUP HELP
# ----------------------------------------------------
@app.on_message(filters.command(["help"]) & filters.group & ~BANNED_USERS)
@LanguageStart
async def help_group(_, message: Message, _lang):
    await message.reply_text(
        _lang["help_2"],
        reply_markup=main_menu_kb(_lang),
    )


# ----------------------------------------------------
# MENU CALLBACK (with pagination)
# ----------------------------------------------------
@app.on_callback_query(filters.regex("^help_menu") & ~BANNED_USERS)
@languageCB
async def help_menu_cb(client, cq: CallbackQuery, _):
    parts = cq.data.split()
    menu_key = parts[1]
    page = int(parts[2]) if len(parts) > 2 else 0

    if menu_key not in HELP_MENUS:
        return await cq.answer("Invalid menu", show_alert=True)

    mod_keys = sorted(HELP_MENUS[menu_key].keys())
    total_pages = (len(mod_keys) + 8) // 9  # ceil division

    if page < 0 or page >= total_pages:
        page = 0

    await cq.message.edit_text(
        _["help_1"],
        reply_markup=module_menu_kb(menu_key, page, total_pages, _),
    )
    await cq.answer()


# ----------------------------------------------------
# MODULE HELP CALLBACK
# ----------------------------------------------------
@app.on_callback_query(filters.regex("^help_mod") & ~BANNED_USERS)
@languageCB
async def help_module_cb(client, cq: CallbackQuery, _):
    _cmd, data = cq.data.split(None, 1)
    menu_key, mod_key = data.split("|", 1)

    helps = HELP_MENUS.get(menu_key, {}).get(mod_key)
    if not helps:
        return await cq.answer("No help found", show_alert=True)

    lang = safe_lang(_)

    text = f"<blockquote><b>{escape(str(lang.get(mod_key, mod_key)))}</b></blockquote>\n"

    combined = []
    for h in helps:
        combined.extend(h.splitlines())

    text += "<blockquote>"
    for line in combined:
        # Escape placeholders like <emoji> / <sticker_id>; keep real HTML tags
        text += f"{safe_html(line)}\n"
    text += "</blockquote>"

    text += (
        "\n⋆｡°✩ <b>𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ-𝐅ᴀᴍ</b> ✩°｡⋆\n"
        f'<a href="{SUPPORT_CHANNEL}">𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ ༭ 𝐎ғғɪᴄɪᴧʟ</a> | '
    )

    await edit_no_preview(
        cq.message,
        text,
        reply_markup=InlineKeyboardMarkup(
            [[
                btn(
                    lang.get("BACK_BUTTON", "Back"),
                    f"help_menu {menu_key}",
                    "DANGER",
                )
            ]]
        ),
    )
    await cq.answer()
