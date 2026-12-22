# -*- coding: utf-8 -*-
"""
SHASHA_SQUAD  —  Global Rich Help  (native Telegram two-column table + banner image)
====================================================================================
Place in:  SHASHA_SQUAD/plugins/rich_help.py      (the ONLY file added)

DEFAULT: Rich Help ON, Collapse ON.  (/richhelp off restores the original help,
/collapse off shows the full table; both choices are saved in MongoDB.)

WHAT IT DOES
    /start, /help and every help menu page (main / category / Back) are ONE rich message:

        [ banner image  (config.START_IMG_URL) ]
        TABLE  heading  ⋆｡°✩ ... ✩°｡⋆            (first line of every <blockquote> of the language string)
               row      <animated emoji> link / text   (the lines under it)
        TABLE  ...
        [ inline keyboard ]

    The tables are built from the language strings (start_2 / help_1 / help_2 in en.yml), nothing is
    hard-coded: each <blockquote> becomes a table, its first line (or any line starting with
    ⋆ ➽ ╔) is the heading, the following lines are the rows, divider lines (⍟────✪) are replaced by
    the table borders, a one-line blockquote stays a blockquote.  Links, mentions, spoilers, bold
    and premium animated emoji (_<ID>) stay inside the cells.

    Opening a module page (callback `help_mod <menu>|<module>`) shows the COMMANDS | DESCRIPTION
    table.  Text before the first "➠" -> COMMANDS, after it -> DESCRIPTION; "➠" is never shown.
    GROUPS: same rich pages as private chats (RICH_IN_GROUPS = True).  Set it to False to keep the
    native photo + caption in groups.  Link previews are switched OFF on every rich message.
    Menu navigation edits the same rich message in place (stateless, restart-safe).  start.py and
    help.py call send_menu() for the first message; OFF or any failure -> native photo + caption.

    Pages are built from help.py's HELP_MENUS (found at runtime in sys.modules), so all
    plugins / future plugins work with no edits.  Emoji markers (_<ID> premium, ^<emoji>
    normal) use premium_animemoji's detection + switches.

TRANSPORT
    Bot API over HTTPS (sendRichMessage / editMessageText + rich_message, documented
    <img src="https://..."> block) first when a banner is used, native Pyrogram rich
    messages as fallback.  If Telegram refuses the banner URL the page is re-sent
    without the image, so the table always shows.  Direct HTTP bypasses the Pyrogram emoji patch,
    so animated emoji are written explicitly as <tg-emoji emoji-id="..."> in the HTML.

LIMITS
    * A photo MESSAGE cannot be turned into a rich message: an old help photo message is replaced
      by a new rich one (same keyboard) and deleted only after the new one was delivered.
    * START_IMG_URL must be a public http(s) image URL.
    * Rich-message identity tracking is in memory; navigation itself needs no state.

COLLAPSE / EXPAND
    Collapse ON (default): the page is short - banner, title, one summary line and the footer.
    Tapping the summary expands the COMMANDS | DESCRIPTION table (a native rich <details>
    block, no callback needed).  Collapse OFF: the table is always expanded.

COMMANDS (config.ADMINS_ID only)
    /richhelp | /richhelp status | /richhelp on | /richhelp off
    /collapse | /collapse status | /collapse on | /collapse off
"""

import asyncio
import html as _html
import importlib
import inspect
import json
import logging
import re
import sys
import time
import urllib.error
import urllib.request
from collections import OrderedDict
from os import getenv

from pyrogram import Client, StopPropagation, filters, raw, types
from pyrogram import utils as _pyro_utils
from pyrogram.enums import ChatType, ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import ADMINS_ID, BANNED_USERS
from SHASHA_SQUAD import app

try:
    from config import SUPPORT_CHANNEL, SUPPORT_CHAT
except Exception:                                    # pragma: no cover
    SUPPORT_CHANNEL = SUPPORT_CHAT = "https://t.me/"
try:
    from config import START_IMG_URL as IMAGE_URL
except Exception:                                    # pragma: no cover
    IMAGE_URL = ""
try:
    from config import BOT_TOKEN
except Exception:                                    # pragma: no cover
    BOT_TOKEN = getenv("BOT_TOKEN", "")

SEP = "➠"
COL_CMD = "ᴄᴏϻϻᴧɴᴅs"
COL_DESC = "ᴅᴇsᴄꝛɪᴘᴛɪᴏɴ"
SETTINGS_ID = "global"
RICH_IN_GROUPS = True        # True : groups get the same rich TABLE message as private chats
                             # False: groups keep the native photo + caption (use it if premium emoji
                             #        show static in your groups)
RICH_HELP_IMAGE = True       # show the START_IMG_URL banner on top of every rich help page
COLLAPSE_LABEL = "ᴛᴀᴘ ᴛᴏ ᴇxᴘᴀɴᴅ ᴄᴏᴍᴍᴀɴᴅs"   # always-visible summary line of the collapsed block

log = logging.getLogger("rich_help")
LOG = "rich_help"
DENIED = "❌ Access denied. Only configured bot admins can control Rich Help."
MSG = app.on_message
CB = app.on_callback_query
MSG_GROUP = 0


# ─────────────────────────────────────────────────────────────────────────────
#  State (default ON) + persistence
# ─────────────────────────────────────────────────────────────────────────────
RICH_HELP_ENABLED = True
COLLAPSE_ENABLED = True      # default: collapsed (tap the summary to expand)


class _State:
    loaded = False
    retry_at = 0.0
    lock = None
    help_mod = None


_ST = _State()


def _bkey(client):
    return "main"


def _token(client):
    return BOT_TOKEN


def _on(client):
    return RICH_HELP_ENABLED


def _set_on(client, value):
    global RICH_HELP_ENABLED
    RICH_HELP_ENABLED = bool(value)


def _collapse(client):
    return COLLAPSE_ENABLED


def _set_collapse(client, value):
    global COLLAPSE_ENABLED
    COLLAPSE_ENABLED = bool(value)


def _is_allowed(client, user_id):
    return user_id in ADMINS_ID


def _col():
    from SHASHA_SQUAD.core.mongo import mongodb      # existing project connection
    return mongodb.richhelp_settings


async def _ensure(client=None):
    if _ST.loaded or time.monotonic() < _ST.retry_at:
        return
    if _ST.lock is None:
        _ST.lock = asyncio.Lock()
    async with _ST.lock:
        if _ST.loaded:
            return
        try:
            doc = await _col().find_one({"_id": SETTINGS_ID})
            _set_on(None, doc.get("enabled", True) if doc else True)   # no saved setting -> ON
            _set_collapse(None, doc.get("collapse", True) if doc else True)
            _ST.loaded = True
        except Exception as exc:                      # DB down -> keep default/RAM value, retry later
            _ST.retry_at = time.monotonic() + 30
            log.warning("rich_help: settings load failed: %s", exc)


async def _persist(client, user_id):
    await _col().update_one(
        {"_id": SETTINGS_ID},
        {"$set": {"enabled": RICH_HELP_ENABLED, "collapse": COLLAPSE_ENABLED,
                  "updated_by": user_id, "updated_at": time.time()}},
        upsert=True,
    )
    _ST.loaded = True


# ─────────────────────────────────────────────────────────────────────────────
#  Emoji layer (re-uses premium_animemoji detection + switches)
# ─────────────────────────────────────────────────────────────────────────────
_PA_NEED = ("_find_all", "_has_marker", "_snapshot", "_PREMIUM", "_NORMAL", "_button_view")
_PA_NAME = "SHASHA_SQUAD.plugins.premium_animemoji"
_PA = {"mod": None, "retry": 0.0, "warned": False}


def _pa_mod():
    """The global emoji plugin (premium_animemoji), found lazily at call time so import order and
    package layout never matter.  None -> the built-in marker handling below is used."""
    m = _PA["mod"]
    if m is not None and sys.modules.get(getattr(m, "__name__", "")) is m:
        return m
    if time.monotonic() < _PA["retry"]:
        return None
    cand = sys.modules.get(_PA_NAME)
    if cand is None or not all(hasattr(cand, n) for n in _PA_NEED):
        cand = None
        for mod in list(sys.modules.values()):
            d = getattr(mod, "__dict__", None)
            if d and "_rewrite" in d and all(n in d for n in _PA_NEED):
                cand = mod
                break
    if cand is None:
        try:
            cand = importlib.import_module(_PA_NAME)
            if not all(hasattr(cand, n) for n in _PA_NEED):
                cand = None
        except Exception:
            cand = None
    _PA["mod"] = cand
    if cand is None:
        _PA["retry"] = time.monotonic() + 30
        if not _PA["warned"]:
            _PA["warned"] = True
            log.warning("%s: premium_animemoji not found - using built-in emoji marker handling", LOG)
    return cand


_FB_RE = re.compile(r"_?<([0-9]{17,19})>|\^<([^<>\s]{1,32})>")


def _fb_find_all(text):
    """Built-in marker finder (only used when premium_animemoji cannot be found)."""
    out = []
    for m in _FB_RE.finditer(text):
        if m.group(1) is not None:
            out.append((m.start(), m.end(), 1, int(m.group(1))))
        else:
            out.append((m.start(), m.end(), 2, m.group(2)))
    return out


def _emoji_find(text):
    """((start, end, kind, value), ...) in text order - kind == _prem_kind() means premium."""
    pa = _pa_mod()
    if pa is not None:
        try:
            return pa._find_all(text) if pa._has_marker(text) else ()
        except Exception as exc:
            log.warning("%s: emoji finder error: %s", LOG, exc)
    return _fb_find_all(text)


def _prem_kind():
    pa = _pa_mod()
    return getattr(pa, "_PREMIUM", 1) if pa is not None else 1


def _emoji_cfg():
    pa = _pa_mod()
    if pa is not None:
        try:
            return pa._snapshot()
        except Exception:
            pass
    return {"premium": True, "normal": True, "text": True, "buttons": True}

_MARK_RE = re.compile(r"_?<[0-9]{17,19}>|\^<[^<>\s]{1,32}>")
_TAG_RE = re.compile(                                # same tag whitelist as help.py's safe_html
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
_TAG_MAP = {"em": "i", "strong": "b", "ins": "u", "del": "s", "strike": "s",
            "spoiler": "tg-spoiler", "tg-spoiler": "tg-spoiler"}
_KEEP = {"b", "i", "u", "s", "code", "pre", "a"}


def _esc(s):
    return _html.escape(s, quote=False)


def _text_html(text):
    """Plain text fragment (may hold emoji markers) -> escaped rich HTML."""
    if not text:
        return ""
    cfg = _emoji_cfg()
    animate, normal = cfg["text"] and cfg["premium"], cfg["text"] and cfg["normal"]
    prem = _prem_kind()
    out, pos, pair_end = [], 0, -1
    for s, e, kind, val in _emoji_find(text):
        out.append(_esc(_html.unescape(text[pos:s])))
        if kind == prem:
            if animate:
                out.append('<tg-emoji emoji-id="%s">✨</tg-emoji>' % val)
                pair_end = e
            else:
                pair_end = -1
        else:                                         # normal: dropped if it is a rendered premium's fallback
            if s != pair_end and normal:
                out.append(_esc(str(val)))
            pair_end = -1
        pos = e
    out.append(_esc(_html.unescape(text[pos:])))
    return "".join(out)


def _inline(raw):
    """One help-line fragment (may contain whitelisted tags + markers) -> rich inline HTML."""
    out = []
    for i, part in enumerate(_TAG_RE.split(raw)):
        if i % 2 == 0:
            out.append(_text_html(part))
            continue
        m = re.match(r"<(/?)\s*([a-zA-Z\-]+)(.*?)>$", part, re.S)
        if not m:
            continue
        closing, name, rest = m.group(1), m.group(2).lower(), m.group(3)
        if name == "emoji" or name == "tg-emoji":
            if closing:
                out.append("</tg-emoji>")
            else:
                ids = re.search(r"(\d+)", rest)
                out.append('<tg-emoji emoji-id="%s">' % ids.group(1) if ids else "")
            continue
        name = _TAG_MAP.get(name, name)
        if name == "blockquote":
            continue
        if name == "tg-spoiler":
            out.append("</tg-spoiler>" if closing else "<tg-spoiler>")
        elif name in _KEEP:
            out.append("</%s>" % name if closing else ("<%s%s>" % (name, rest) if name == "a" else "<%s>" % name))
    return "".join(out)


def _plain(raw):
    """Fragment -> plain text (tags and markers dropped, placeholders like <reply> kept)."""
    s = "".join(p for i, p in enumerate(_TAG_RE.split(raw)) if i % 2 == 0)
    return _html.unescape(_MARK_RE.sub("", s)).strip()


def _split_left(left):
    """Leading emoji markers -> prefix; the rest is the command text."""
    pos = 0
    for s, e, _k, _v in _emoji_find(left):
        if left[pos:s].strip() == "":
            pos = e
        else:
            break
    return left[:pos], left[pos:]


def _row(line):
    """help line -> (left_cell_html, right_cell_html) or None when it has no usable '➠'."""
    if SEP not in line:
        return None
    left, right = line.split(SEP, 1)                  # FIRST separator only
    if not _plain(left):
        return None
    prefix, cmd = _split_left(left.strip())
    pre = _text_html(prefix).strip()
    cell = (pre + " " if pre else "") + "<code>%s</code>" % _esc(_plain(cmd))
    return cell, (_inline(right.strip()) or "&nbsp;")


# ─────────────────────────────────────────────────────────────────────────────
#  Menu text (Pyrogram default Markdown+HTML) -> rich HTML
#  help_1 / help_2 are written with **bold**, [text](url), ||spoiler||, <blockquote> ...
#  and are normally parsed by Pyrogram.  We parse them the same way, then convert the
#  resulting entities, so links / bold / quotes / emoji render exactly like the original.
# ─────────────────────────────────────────────────────────────────────────────
_KIND = {}
for _n, _k in (("MessageEntityBold", "b"), ("MessageEntityItalic", "i"),
               ("MessageEntityUnderline", "u"), ("MessageEntityStrike", "s"),
               ("MessageEntityCode", "code"), ("MessageEntityPre", "pre"),
               ("MessageEntitySpoiler", "spoiler"), ("MessageEntityTextUrl", "a"),
               ("MessageEntityMentionName", "mention"), ("MessageEntityCustomEmoji", "emoji"),
               ("MessageEntityBlockquote", "quote")):
    if hasattr(raw.types, _n):
        _KIND[getattr(raw.types, _n)] = _k


def _tags(kind, arg):
    if kind == "a":
        arg = str(arg).replace(_MENTION_SENT, "tg://user?id=")
        return '<a href="%s">' % _html.escape(arg, quote=True), "</a>"
    if kind == "mention":
        return '<a href="tg://user?id=%s">' % arg, "</a>"
    if kind == "emoji":
        return '<tg-emoji emoji-id="%s">' % arg, "</tg-emoji>"
    if kind == "spoiler":
        return "<tg-spoiler>", "</tg-spoiler>"
    return "<%s>" % kind, "</%s>" % kind


def _char_entities(text, entities):
    """raw entities (UTF-16 offsets) -> [(start, end, kind, arg)] in Python str indices."""
    pos16, p = [0], 0
    for ch in text:
        p += 2 if ord(ch) > 0xFFFF else 1
        pos16.append(p)
    back = {v: i for i, v in enumerate(pos16)}
    out = []
    for e in entities or []:
        kind = _KIND.get(type(e))
        if not kind:
            continue
        s, t = back.get(e.offset), back.get(e.offset + e.length)
        if s is None or t is None or t <= s:
            continue
        arg = (getattr(e, "url", None) if kind == "a" else
               getattr(e, "user_id", None) if kind == "mention" else
               getattr(e, "document_id", None) if kind == "emoji" else None)
        if kind in ("a", "mention", "emoji") and arg is None:
            continue
        out.append((s, t, kind, arg))
    out.sort(key=lambda x: (x[0], -x[1]))
    return out


def _render(text, ents, a, b):
    """HTML for text[a:b]; `ents` already clipped to [a, b] and sorted."""
    out, pos, i = [], a, 0
    while i < len(ents):
        s, e, kind, arg = ents[i]
        if s < pos:
            i += 1
            continue
        out.append(_esc(text[pos:s]))
        inner, j = [], i + 1
        while j < len(ents) and ents[j][0] < e:
            inner.append((ents[j][0], min(ents[j][1], e), ents[j][2], ents[j][3]))
            j += 1
        o, c = _tags(kind, arg)
        out.append(o + (_esc(text[s:e]) if kind == "emoji" else _render(text, inner, s, e)) + c)
        pos, i = e, j
    out.append(_esc(text[pos:b]))
    return "".join(out)


def _clip(ents, a, b):
    res = []
    for s, e, kind, arg in ents:
        if kind == "quote":
            continue
        s2, e2 = max(s, a), min(e, b)
        if e2 > s2:
            res.append((s2, e2, kind, arg))
    return res


def _span(text, a, b):
    while a < b and (text[a].isspace() or text[a] == "\u2800"):
        a += 1
    while b > a and (text[b - 1].isspace() or text[b - 1] == "\u2800"):
        b -= 1
    return a, b


def _apply_markers(text, ents):
    """Resolve _<ID> / ^<emoji> markers in `text` (character coordinates) following the emoji
    plugin's rules (Premium / Normal / Text switches, fallback pairs, space eating) and re-map the
    existing entities (links, bold, quotes ...) - entities are NEVER dropped."""
    if not text:
        return text, ents
    matches = _emoji_find(text)
    if not matches:
        return text, ents
    cfg = _emoji_cfg()
    animate, normal = cfg["text"] and cfg["premium"], cfg["text"] and cfg["normal"]
    prem = _prem_kind()
    out, edits, emoji = [], [], []
    pos = newpos = 0
    pair_end, tail = -1, ""
    for s, e, kind, val in matches:
        seg = text[pos:s]
        out.append(seg)
        newpos += len(seg)
        if seg:
            tail = seg[-1]
        if kind == prem:
            if animate:
                rep = "✨"
                emoji.append((newpos, newpos + 1, "emoji", val))
                pair_end = e
            else:
                rep, pair_end = "", -1
        else:
            rep = str(val) if normal else ""
            if s == pair_end:                         # fallback of a rendered premium emoji
                rep = ""
            pair_end = -1
        e_end = e
        if not rep and text[e:e + 1] == " " and (tail == "" or tail in " \n"):
            e_end = e + 1                             # a removed marker eats ONE following space
        out.append(rep)
        edits.append((s, e_end, len(rep), newpos))
        newpos += len(rep)
        if rep:
            tail = rep[-1]
        pos = e_end
    out.append(text[pos:])

    def mp(p):
        shift = 0
        for s, e, nl, ns in edits:
            if p >= e:
                shift += nl - (e - s)
            elif p > s:
                return ns + min(p - s, nl)
            else:
                break
        return p + shift

    new_ents = []
    for s, t, kind, arg in ents:
        ns, nt = mp(s), mp(t)
        if nt > ns:
            new_ents.append((ns, nt, kind, arg))
    new_ents.extend(emoji)
    new_ents.sort(key=lambda x: (x[0], -x[1]))
    return "".join(out), new_ents


def _line_items(text, entities):
    """Parsed text + entities -> [(quote_index | None, body_html, plain_text)] per non-empty line.
    Emoji markers are resolved here (animated <tg-emoji> / normal / hidden) and every entity
    (links, mentions, bold, spoiler ...) is re-mapped, never dropped."""
    ents = _char_entities(text, entities)
    text, ents = _apply_markers(text, ents)
    quotes = [(s, e) for s, e, k, _ in ents if k == "quote"]
    items, off = [], 0
    for ln in text.split("\n"):
        a, b = off, off + len(ln)
        off = b + 1
        a2, b2 = _span(text, a, b)
        if a2 >= b2:
            continue
        body = _render(text, _clip(ents, a2, b2), a2, b2)
        if not body.strip():
            continue
        want = next((n for n, (qs, qe) in enumerate(quotes) if qs <= a2 and qe >= b2), None)
        items.append((want, body, text[a2:b2]))
    return items


def _entities_html(text, entities):
    """Parsed text + entities -> rich paragraphs; every blockquote entity stays its OWN <blockquote>."""
    out, cur = [], None
    for want, body, _plain_line in _line_items(text, entities):
        if cur is not None and want != cur:
            out.append("</blockquote>")
        if want is not None and want != cur:
            out.append("<blockquote>")
        cur = want
        out.append("<p>%s</p>" % body)
    if cur is not None:
        out.append("</blockquote>")
    return "".join(out)


_HEAD_START = ("⋆", "➽", "╔")          # a line starting with one of these opens a new table
_BAR_LEFT = re.compile(r"^((?:<tg-emoji[^>]*>[^<]*</tg-emoji>|[^\s<|\w])?)\s*\|\s*")


def _row_cell(body):
    """'<emoji> | <link>' -> '<emoji> <link>' (the ' | ' column bar is replaced by the table cell)."""
    return _BAR_LEFT.sub(lambda m: (m.group(1) + " ") if m.group(1) else "", body, count=1)


def _table_html(head, rows):
    return ('<table bordered striped><tr><th align="center">%s</th></tr>%s</table>'
            % (head, "".join('<tr><td align="left" valign="middle">%s</td></tr>' % _row_cell(r)
                             for r in rows)))


def _entities_tables(text, entities):
    """Menu text -> rich TABLES.  Every <blockquote> of the language string becomes table(s):
    its first line (or any line starting with ⋆ / ➽ / ╔) is a table HEADING, the lines under it
    are the ROWS.  Pure divider lines (⍟────✪) are replaced by the table borders.  A blockquote
    with only one line stays a <blockquote>.  Text outside blockquotes stays paragraphs.
    Links, mentions, spoilers, bold and animated emoji are kept inside the cells."""
    out, group, gid = [], [], None

    def flush():
        nonlocal group
        if group is None or not group:
            group = []
            return
        head, rows, first = None, [], True

        def close():
            if head is None:
                return
            out.append(_table_html(head, rows) if rows else "<blockquote><p>%s</p></blockquote>" % head)

        for body, plain in group:
            divider = (not any(c.isalnum() for c in plain)
                       and "<tg-emoji" not in body and "<a " not in body)
            if divider:
                continue
            if first or plain.lstrip().startswith(_HEAD_START):
                close()
                head, rows, first = body, [], False
            else:
                rows.append(body)
        close()
        group = []

    for want, body, plain in _line_items(text, entities):
        if want is None:
            flush()
            gid = None
            out.append("<p>%s</p>" % body)
            continue
        if gid is not None and want != gid:
            flush()
        gid = want
        group.append((body, plain))
    flush()
    return "".join(out)


async def _raw_entities(entities):
    """Whatever the Pyrogram build returns (raw TL or high-level MessageEntity) -> raw TL entities."""
    out = []
    for e in entities or []:
        if isinstance(e, raw.core.TLObject):
            out.append(e)
            continue
        try:
            out.append(await e.write())
        except Exception as exc:
            log.info("%s: entity skipped (%s)", LOG, exc)
    return out


_MENTION_RE = re.compile(r"tg://user\?id=(\d+)")
_MENTION_SENT = "https://tg-mention.invalid/user?id="    # stand-in URL, turned back in _tags()


async def _parse_once(client, text):
    mode = getattr(client, "parse_mode", None)
    try:
        return await _pyro_utils.parse_text_entities(client, text, mode, None)
    except AttributeError:
        return await client.parser.parse(text, mode)


async def _parse_menu(client, text):
    """Same parser Pyrogram applies to the original message (default Markdown+HTML).
    A user mention (tg://user?id=N) needs the parser to resolve the user; if that fails the text is
    parsed again with a stand-in URL so the mention stays a clickable link (never visible markup)."""
    try:
        d = await _parse_once(client, text)
    except Exception as exc:
        if not _MENTION_RE.search(text):
            raise
        log.info("%s: mention could not be resolved (%s), parsing with stand-in links", LOG, exc)
        d = await _parse_once(client, _MENTION_RE.sub(lambda m: _MENTION_SENT + m.group(1), text))
    ents = await _raw_entities(d["entities"])
    if not ents:
        log.info("%s: menu text parsed without entities", LOG)
    return d["message"], ents


def _img_html(url):
    if not RICH_HELP_IMAGE or not url or not str(url).lower().startswith(("http://", "https://")):
        return ""
    return '<img src="%s"/>' % _html.escape(str(url), quote=True)


def _paras(text):
    """Plain/HTML-ish menu text -> rich paragraphs (nothing dropped)."""
    out = []
    for line in str(text).splitlines():
        line = line.strip()
        if line:
            body = _inline(line)
            if body.strip():
                out.append("<p>%s</p>" % body)
    return "".join(out)


def build_rich_html(title, helps, image="", collapse=True):
    """Whole module page -> rich message HTML.

    collapse=True : banner + title + a one-line <details> summary; the table (and any
                    explanatory lines) open when the user taps the summary -> short caption.
    collapse=False: banner + title + full table, always visible."""
    out = [image, "<blockquote><p><b>%s</b></p></blockquote>" % _text_html(str(title))]
    body, rows, count = [], [], [0]

    def flush():
        if rows:
            body.append('<table bordered striped><tr><th align="center">%s</th>'
                        '<th align="center">%s</th></tr>%s</table>' % (COL_CMD, COL_DESC, "".join(rows)))
            rows.clear()

    for block in helps:
        for line in block.splitlines():
            line = line.strip()
            if not line:
                continue
            r = _row(line)
            if r:
                count[0] += 1
                rows.append('<tr><td align="left" valign="middle">%s</td>'
                            '<td align="left" valign="middle">%s</td></tr>' % r)
            else:                                     # explanatory text: kept, never dropped
                flush()
                text = _inline(line)
                if text.strip():
                    body.append("<p>%s</p>" % text)
    flush()
    content = "".join(body)
    if collapse and content:
        label = "%s (%d)" % (COLLAPSE_LABEL, count[0]) if count[0] else COLLAPSE_LABEL
        out.append("<details><summary>%s</summary>%s</details>" % (_esc(label), content))
    else:
        out.append(content)
    out.append("<p>⋆｡°✩ <b>𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ-𝐅ᴀᴍ</b> ✩°｡⋆</p>")
    out.append('<p><a href="%s">𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ ༭ 𝐎ғғɪᴄɪᴧʟ</a> | <a href="%s">𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ ༭ 𝐒𝚀ᴜᴧᴅ</a></p>'
               % (_html.escape(str(SUPPORT_CHANNEL), quote=True), _html.escape(str(SUPPORT_CHAT), quote=True)))
    return "".join(out)


async def build_menu_html(client, text, image=""):
    """Main / category menu text -> rich message HTML (keeps the banner on navigation)."""
    text = str(text)
    try:
        msg, ents = await _parse_menu(client, text)
        body = _entities_tables(msg, ents)
    except Exception as exc:
        log.warning("%s: menu parse failed (%s), using inline fallback", LOG, exc)
        body = _paras(text)
    return image + body


# ─────────────────────────────────────────────────────────────────────────────
#  Transport: Bot API over HTTPS (documented <img> support) and native Pyrogram rich messages
# ─────────────────────────────────────────────────────────────────────────────
def _native_ok():
    try:
        return (hasattr(Client, "send_rich_message") and hasattr(types, "InputRichMessage")
                and "rich_message" in inspect.signature(Message.edit_text).parameters)
    except Exception:
        return False


def _http_sync(token, method, payload):
    req = urllib.request.Request(
        "https://api.telegram.org/bot%s/%s" % (token, method),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read() or b"{}")
        except Exception:
            return {"ok": False, "description": "HTTP %s" % e.code}


async def _http(token, method, payload):
    return await asyncio.get_running_loop().run_in_executor(None, _http_sync, token, method, payload)


def _btn_text(label, icon=None):
    """Button label with emoji markers -> (clean text, icon_custom_emoji_id)."""
    label = str(label)
    pa = _pa_mod()
    if pa is not None:
        try:
            return pa._button_view(label, icon)
        except Exception as exc:
            log.warning("%s: button emoji error: %s", LOG, exc)
    cfg = _emoji_cfg()
    prem, out, pos, icon_id, pair_end = _prem_kind(), [], 0, icon, -1
    for s, e, kind, val in _emoji_find(label):
        out.append(label[pos:s])
        if kind == prem:
            pair_end = -1
            if icon_id is None and cfg["buttons"] and cfg["premium"]:
                icon_id, pair_end = val, e
        else:
            if s != pair_end and cfg["buttons"] and cfg["normal"]:
                out.append(str(val))
            pair_end = -1
        pos = e
    out.append(label[pos:])
    text = "".join(out).strip()
    return (text or ("" if icon_id else "•")), icon_id


def _strip_icons(kb):
    return {"inline_keyboard": [[{k: v for k, v in b.items() if k != "icon_custom_emoji_id"} for b in row]
                                for row in kb["inline_keyboard"]]}


def _markup_dict(markup):
    """pyrogram InlineKeyboardMarkup -> Bot API reply_markup (keeps callback_data / url, premium icons)."""
    rows = []
    for row in markup.inline_keyboard:
        out = []
        for b in row:
            text, icon = _btn_text(b.text, getattr(b, "icon_custom_emoji_id", None))
            d = {"text": text or "•"}
            if getattr(b, "callback_data", None) is not None:
                cd = b.callback_data
                d["callback_data"] = cd.decode() if isinstance(cd, bytes) else str(cd)
            elif getattr(b, "url", None):
                d["url"] = b.url
            else:
                continue
            if icon:
                d["icon_custom_emoji_id"] = str(icon)
            out.append(d)
        if out:
            rows.append(out)
    return {"inline_keyboard": rows}


def _rich_chat(chat):
    """Rich messages: private chats always, groups only when RICH_IN_GROUPS is True."""
    return RICH_IN_GROUPS or getattr(chat, "type", None) == ChatType.PRIVATE


def _has_media(msg):
    return bool(msg.photo or msg.video or msg.animation or msg.document)


def _native_kw_sets(extra):
    """kwargs combinations for the native Pyrogram call, richest first (link preview OFF + extras)."""
    try:
        nop = {"link_preview_options": types.LinkPreviewOptions(is_disabled=True)}
    except Exception:
        nop = {}
    sets = [dict(extra, **nop), dict(extra), dict(nop), {}]
    seen, out = [], []
    for s in sets:
        if s not in seen:
            seen.append(s)
            out.append(s)
    return out


async def _deliver(client, chat_id, msg, body, markup, replace, reply_to=None):
    """One rich message, link previews OFF.  replace=True -> NEW message (sendRichMessage);
    replace=False -> edit `msg`.  -> (ok, message_id)."""
    token = _token(client)
    routes = ["http", "native"] if "<img" in body else ["native", "http"]
    errs = []
    for route in routes:
        if route == "native" and _native_ok():
            try:
                rich = types.InputRichMessage(html=body)
                last = None
                for kw in _native_kw_sets({"reply_to_message_id": reply_to} if (replace and reply_to) else {}):
                    try:
                        if replace:
                            m = await client.send_rich_message(chat_id, rich, reply_markup=markup, **kw)
                            return True, m.id
                        await msg.edit_text(rich_message=rich, reply_markup=markup, **kw)
                        return True, msg.id
                    except TypeError as exc:           # this build does not know that argument -> next set
                        last = exc
                if last:
                    raise last
            except Exception as exc:
                if not replace and "NOT_MODIFIED" in str(exc).upper():
                    return True, msg.id
                errs.append("native: %s" % exc)
        elif route == "http" and token:
            kb = _markup_dict(markup)

            def payload(kb_, no_preview):
                if replace:
                    p = {"chat_id": chat_id, "rich_message": {"html": body}, "reply_markup": kb_}
                    if reply_to:
                        p["reply_parameters"] = {"message_id": reply_to, "allow_sending_without_reply": True}
                    method = "sendRichMessage"
                else:
                    p = {"chat_id": chat_id, "message_id": msg.id,
                         "rich_message": {"html": body}, "reply_markup": kb_}
                    method = "editMessageText"
                if no_preview:
                    p["link_preview_options"] = {"is_disabled": True}
                return method, p

            async def call(kb_):
                method, p = payload(kb_, True)
                res = await _http(token, method, p)
                desc = str(res.get("description", "")).lower()
                if not res.get("ok") and "not modified" not in desc:
                    method, p = payload(kb_, False)    # this API build refused the preview option
                    res = await _http(token, method, p)
                return res

            res = await call(kb)
            if not res.get("ok") and "icon_custom_emoji_id" in json.dumps(kb):
                kb = _strip_icons(kb)                  # Telegram refused the button icons: retry without
                res = await call(kb)
            if res.get("ok"):
                new_id = (res.get("result") or {}).get("message_id") if replace else msg.id
                return True, new_id or (msg.id if msg else None)
            if not replace and "not modified" in str(res.get("description", "")).lower():
                return True, msg.id
            errs.append("http: %s" % res.get("description"))
    log.warning("%s: delivery failed (%s)", LOG, "; ".join(errs))
    return False, None


async def _send_rich(client, msg, body, markup, replace=None):
    """Show `body` as a rich message in place of msg -> (ok, new_message_id, old_must_be_deleted).
    A photo message cannot be edited into a rich message, so it is replaced; a rich message
    (tracked, or a plain text one) is edited IN PLACE so its id never changes."""
    if replace is None:
        replace = _replace_needed(client, msg)
    ok, mid = await _deliver(client, msg.chat.id, msg, body, markup, replace)
    return ok, (mid if ok else None), (replace and ok)


async def _show(client, msg, html_img, html_plain, markup):
    """Banner image first; if Telegram refuses the image, retry without it.  If editing in place
    fails altogether, a fresh rich message is sent (the old one is deleted only after that)."""
    res = await _send_rich(client, msg, html_img, markup)
    if not res[0] and html_plain != html_img:
        res = await _send_rich(client, msg, html_plain, markup)
    if not res[0] and not _replace_needed(client, msg):
        res = await _send_rich(client, msg, html_img, markup, replace=True)
        if not res[0] and html_plain != html_img:
            res = await _send_rich(client, msg, html_plain, markup, replace=True)
    return res


async def send_menu(client, chat_id, text, markup, reply_to=None):
    """PUBLIC (used by start.py / help.py): send a menu string as ONE rich message
    (banner image + table body + inline keyboard).  -> new message id, or None when Rich Help is
    OFF or delivery failed (the caller then sends its native photo + caption instead)."""
    await _ensure(client)
    if not _on(client) or (chat_id < 0 and not RICH_IN_GROUPS):
        return None                                   # groups: caller sends its native photo + caption
    try:
        img = _img_html(IMAGE_URL)
        for body in ((await build_menu_html(client, text, img), await build_menu_html(client, text, ""))
                     if img else (await build_menu_html(client, text, ""),)):
            ok, mid = await _deliver(client, chat_id, None, body, markup, True, reply_to)
            if not ok and reply_to:
                ok, mid = await _deliver(client, chat_id, None, body, markup, True, None)
            if ok:
                _track(client, chat_id, mid)
                return mid
    except Exception:
        log.exception("%s: send_menu failed", LOG)
    return None


# ─────────────────────────────────────────────────────────────────────────────
#  Interception of the existing help callbacks (help.py is never edited)
# ─────────────────────────────────────────────────────────────────────────────
_RICH_MSGS = OrderedDict()          # (bot, chat_id, message_id) of help messages shown as rich


def _track(client, chat_id, msg_id):
    _RICH_MSGS[(_bkey(client), chat_id, msg_id)] = True
    while len(_RICH_MSGS) > 5000:
        _RICH_MSGS.popitem(last=False)


def _is_rich_msg(client, msg):
    return (_bkey(client), msg.chat.id, msg.id) in _RICH_MSGS


def _replace_needed(client, msg):
    """True for a photo / media message that is not one of our rich messages."""
    return _has_media(msg) and not _is_rich_msg(client, msg)


def _find_help_module():
    mod = _ST.help_mod
    if mod is not None and sys.modules.get(mod.__name__) is mod:
        return mod
    for m in list(sys.modules.values()):
        d = getattr(m, "__dict__", None)
        if d and "HELP_MENUS" in d and "help_module_cb" in d:
            _ST.help_mod = m
            return m
    return None


async def _lang(cq):
    from SHASHA_SQUAD.utils.database import get_lang
    from strings import get_string
    lang = get_string(await get_lang(cq.message.chat.id))
    return lang if isinstance(lang, dict) else None


async def _finish(client, cq, res):
    ok, new_id, delete_old = res
    if not ok:
        return False                                  # caller falls back to the original renderer
    if delete_old:
        try:
            await cq.message.delete()
        except Exception as exc:
            log.info("%s: old help message not deleted: %s", LOG, exc)
    _track(client, cq.message.chat.id, new_id)
    try:
        await cq.answer()
    except Exception:
        pass
    return True


@CB(filters.regex(r"^help_mod") & ~BANNED_USERS, group=-5)
async def rich_help_mod(client, cq: CallbackQuery):
    """Module page: banner + title + COMMANDS | DESCRIPTION table + footer."""
    await _ensure(client)
    if not _on(client) or not cq.message or not _rich_chat(cq.message.chat):
        return                                         # original help_module_cb runs
    try:
        hm = _find_help_module()
        if hm is None:
            return
        _cmd, data = cq.data.split(None, 1)
        menu_key, mod_key = data.split("|", 1)
        helps = hm.HELP_MENUS.get(menu_key, {}).get(mod_key)
        lang = await _lang(cq)
        if not helps or lang is None:
            return
        title = lang.get(mod_key, mod_key)
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            str(lang.get("BACK_BUTTON", "Back")), callback_data="help_menu %s" % menu_key)]])
        img = _img_html(IMAGE_URL)
        collapse = _collapse(client)
        res = await _show(client, cq.message, build_rich_html(title, helps, img, collapse),
                          build_rich_html(title, helps, "", collapse), markup)
        if not await _finish(client, cq, res):
            return
    except StopPropagation:
        raise
    except Exception:
        log.exception("%s: failed, original help shown", LOG)
        return
    raise StopPropagation


@CB(filters.regex(r"^(help_menu|settings_back_helper)") & ~BANNED_USERS, group=-5)
async def rich_help_nav(client, cq: CallbackQuery):
    """Main menu / category / pagination / Back: the same rich message (banner + table body +
    links + animated emoji + keyboard) is edited IN PLACE.  Stateless (callback data only), so
    old keyboards keep working after a restart; an old photo help message is replaced by one rich
    message.  Any failure -> help.py's native photo + caption handler runs."""
    await _ensure(client)
    if not _on(client) or not cq.message or not _rich_chat(cq.message.chat):
        return                                         # original handlers run
    try:
        hm = _find_help_module()
        lang = await _lang(cq)
        if hm is None or lang is None:
            return
        if cq.data.startswith("settings_back_helper"):
            text, markup = lang["help_1"], hm.main_menu_kb(lang)
        else:
            parts = cq.data.split()
            menu_key = parts[1]
            page = int(parts[2]) if len(parts) > 2 else 0
            if menu_key not in hm.HELP_MENUS:
                return
            total_pages = (len(hm.HELP_MENUS[menu_key]) + 8) // 9
            if page < 0 or page >= total_pages:
                page = 0
            text, markup = lang["help_1"], hm.module_menu_kb(menu_key, page, total_pages, lang)
        img = _img_html(IMAGE_URL)
        res = await _show(client, cq.message, await build_menu_html(client, text, img),
                          await build_menu_html(client, text, ""), markup)
        if not await _finish(client, cq, res):
            return
    except StopPropagation:
        raise
    except Exception:
        log.exception("%s: navigation failed, original handler runs", LOG)
        return
    raise StopPropagation


# ─────────────────────────────────────────────────────────────────────────────
#  /richhelp
# ─────────────────────────────────────────────────────────────────────────────
def _status_text(client):
    st = "🟢 ENABLED" if _on(client) else "🔴 DISABLED"
    mode = "Bot API (HTTP)" if _token(client) else ("native" if _native_ok() else "unavailable")
    img = "ON" if (RICH_HELP_IMAGE and _img_html(IMAGE_URL)) else "OFF"
    emo = "linked" if _pa_mod() is not None else "built-in fallback"
    return ("<b>✨ RICH HELP SETTINGS</b>\n\n"
            f"Status: {st}\n"
            f"Banner image: {img}\n"
            f"Emoji layer: {emo}\n"
            f"Collapse: {'🟢 ON (tap to expand)' if _collapse(client) else '🔴 OFF (always expanded)'}\n"
            f"Transport: {mode}\n\n"
            "<code>/richhelp on</code>\n<code>/richhelp off</code>\n"
            "<code>/collapse on</code>\n<code>/collapse off</code>")


@MSG(filters.command("richhelp"), group=MSG_GROUP)
async def richhelp_cmd(client, message):
    user = message.from_user
    if not user or not _is_allowed(client, user.id):
        return await message.reply_text(DENIED)
    await _ensure(client)
    args = [a.lower() for a in message.command[1:]]
    if not args or args == ["status"]:
        return await message.reply_text(_status_text(client), parse_mode=ParseMode.HTML)
    if len(args) != 1 or args[0] not in ("on", "off"):
        return await message.reply_text("⚠️ Invalid usage.\n\n" + _status_text(client), parse_mode=ParseMode.HTML)
    _set_on(client, args[0] == "on")
    note = ""
    try:
        await _persist(client, user.id)
    except Exception:
        note = "\n\n⚠️ Applied now, but could not be saved to the database (resets on restart)."
    await message.reply_text("✅ Updated.\n\n" + _status_text(client) + note, parse_mode=ParseMode.HTML)



@MSG(filters.command("collapse"), group=MSG_GROUP)
async def collapse_cmd(client, message):
    """/collapse on|off|status - collapsed = short page, tap the summary to expand."""
    user = message.from_user
    if not user or not _is_allowed(client, user.id):
        return await message.reply_text(DENIED.replace("control Rich Help", "control Collapse"))
    await _ensure(client)
    args = [a.lower() for a in message.command[1:]]
    if not args or args == ["status"]:
        return await message.reply_text(_status_text(client), parse_mode=ParseMode.HTML)
    if len(args) != 1 or args[0] not in ("on", "off"):
        return await message.reply_text("⚠️ Invalid usage.\n\n" + _status_text(client), parse_mode=ParseMode.HTML)
    _set_collapse(client, args[0] == "on")
    note = ""
    try:
        await _persist(client, user.id)
    except Exception:
        note = "\n\n⚠️ Applied now, but could not be saved to the database (resets on restart)."
    await message.reply_text("✅ Updated.\n\n" + _status_text(client) + note, parse_mode=ParseMode.HTML)


# ─────────────────────────────────────────────────────────────────────────────
#  Module metadata (help menu)
# ─────────────────────────────────────────────────────────────────────────────
__menu__ = "CMD_PRO"
__mod_name__ = "H_B_101"
__help__ = """
_<5940628172021175671>^<🔻> /richhelp ➠ ꜱʜᴏᴡ ʀɪᴄʜ ʜᴇʟᴘ ꜱᴛᴀᴛᴜꜱ (ʙᴏᴛ ᴀᴅᴍɪɴꜱ ᴏɴʟʏ)
_<5940628172021175671>^<🔻> /richhelp on ➠ ᴇɴᴀʙʟᴇ ᴛʜᴇ ᴛᴡᴏ-ᴄᴏʟᴜᴍɴ ᴛᴀʙʟᴇ ʜᴇʟᴘ ᴍᴇɴᴜ ɢʟᴏʙᴀʟʟʏ (ᴅᴇꜰᴀᴜʟᴛ: ᴏɴ)
_<5940628172021175671>^<🔻> /richhelp off ➠ ʀᴇꜱᴛᴏʀᴇ ᴛʜᴇ ᴏʀɪɢɪɴᴀʟ ʜᴇʟᴘ ᴍᴇɴᴜ ʟᴀʏᴏᴜᴛ
_<5940628172021175671>^<🔻> /collapse ➠ ꜱʜᴏᴡ ᴄᴏʟʟᴀᴘꜱᴇ ꜱᴛᴀᴛᴜꜱ (ᴅᴇꜰᴀᴜʟᴛ: ᴏɴ)
_<5940628172021175671>^<🔻> /collapse on ➠ ꜱʜᴏʀᴛ ʜᴇʟᴘ ᴘᴀɢᴇ, ᴛᴀᴘ ᴛʜᴇ ꜱᴜᴍᴍᴀʀʏ ᴛᴏ ᴇxᴘᴀɴᴅ
_<5940628172021175671>^<🔻> /collapse off ➠ ᴀʟᴡᴀʏꜱ ꜱʜᴏᴡ ᴛʜᴇ ꜰᴜʟʟ ᴛᴀʙʟᴇ
"""
