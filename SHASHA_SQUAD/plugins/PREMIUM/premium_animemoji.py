# -*- coding: utf-8 -*-
"""
SHASHA_SQUAD  —  Global Dual Emoji layer  (Premium Animated  +  Normal Unicode)
===============================================================================
Place in:  SHASHA_SQUAD/plugins/premium_animemoji.py
No other plugin / en.yml / loader needs to be edited.

TWO MARKER TYPES (anywhere: plugin strings, en.yml / any language yml, button text)
----------------------------------------------------------------------------------
PREMIUM  (Telegram animated custom emoji)      _<EMOJI_ID>
NORMAL   (ordinary Unicode emoji / symbol)     ^<EMOJI>

    "_<5399841186150104031>^<❖> MUSIC BOT STREAMING"
    "^<❍> _<4970176665062736422>Stream type ➥ {0}"
    "Hey .._<6183916384049701893> how r u?^<🎵>"

(`<ID>` and a bare 17-19 digit ID are accepted for premium too - legacy syntax.)
The marker characters (`_<` `^<` `>`) and the raw ID are NEVER shown to users.

RENDERING MATRIX
    Premium  Normal   Result for  "_<ID>^<❖> TEXT"
    ON       OFF      animated emoji + TEXT
    OFF      ON       ❖ TEXT
    ON       ON       animated emoji + TEXT   (the ^<..> written directly after a
                                               rendered _<..> is its FALLBACK, so it
                                               is dropped - never shown twice)
    OFF      OFF      TEXT
    A ^<..> that is NOT directly after a rendered premium marker is always a
    normal emoji and follows the Normal switch.  ^<..> accepts ASCII too
    (^<II>, ^<PLAY>, ^<PAUSE>) as well as any Unicode symbol (^<▷> ^<↺> ^<‣‣I>).
    Markers are REMOVED from the output - never replaced by blank / zero-width /
    braille / word-joiner characters.  An icon-only button keeps an EMPTY text
    next to its custom-emoji icon.

HOW IT WORKS
    TEXT   : Client.invoke() is wrapped once -> every send / edit / caption /
             media-group / inline-result goes through it.
             premium marker -> placeholder emoji + MessageEntityCustomEmoji
                               (UTF-16 offsets, existing entities re-mapped)
             normal marker  -> the Unicode emoji itself (plain text)
             disabled       -> the marker is removed completely.
    BUTTONS: InlineKeyboardButton.write() is wrapped once.
             premium marker -> icon_custom_emoji_id (if this Pyrogram supports it)
             normal marker  -> emoji written into the button text
             The plugin's own button objects are never mutated (a copy is used).
    PLAIN  : callback-answer text, inline-result title / description (no entities
             are possible there): premium removed, normal rendered per setting.
    code / pre entities are left untouched.

COMMANDS (group owners + config.ADMINS_ID only)
    /animemoji                      status
    /animemoji premium              premium ON,  normal OFF
    /animemoji normal               normal  ON,  premium OFF
    /animemoji both                 both ON
    /animemoji none                 both OFF
    /animemoji premium on|off       premium only (normal unchanged)
    /animemoji normal on|off        normal only  (premium unchanged)
    /animemoji on | off             legacy: master switch, text + buttons
    /animemoji text on | off        legacy: message emojis only
    /animemoji buttons on | off     legacy: inline-button emojis only

    premium/normal choose WHICH emoji kind is shown; text/buttons choose WHERE
    the emoji layer is active.  An emoji kind is visible on a surface only when
    both its own switch and that surface's switch are ON.

Settings are stored in MongoDB (MONGO_DB_URI, collection `animemoji_settings`)
and cached in RAM; a command updates RAM instantly and the DB.

LIMITATIONS (cannot be covered by any Client.invoke patch)
    * Requests that do not pass through the patched Pyrogram Client (direct Bot
      API HTTP calls, other libraries, a second un-patched Client class).
    * Reply-keyboard (KeyboardButton) texts - they are echoed back as user
      messages, so they are intentionally not rewritten.
    * Chat titles, bot name / description / command lists and similar profile
      fields (not message content).
    * Premium emoji only render for clients that can display custom emoji in
      that chat; Telegram itself decides this.
"""

import asyncio
import copy
import functools
import inspect
import re
import time

from pyrogram import Client, filters, raw
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import InlineKeyboardButton

from config import ADMINS_ID
from SHASHA_SQUAD import app

MIN_DIGITS = 17
MAX_DIGITS = 19
PLACEHOLDER = "✨"          # base char Telegram replaces with the animated emoji
BLANK = "\u2800"           # message-only fallback (empty message); NEVER used for buttons
ICON_FALLBACK_TEXT = "•"     # last-resort text, only after Telegram rejected an empty button text
SETTINGS_COLLECTION = "animemoji_settings"
SETTINGS_DOC_ID = "global"
NORMAL_MAX_LEN = 32          # max chars inside ^<...>  (longest ZWJ family ≈ 11 cps)

# ─────────────────────────────────────────────────────────────────────────────
#  Settings (RAM cache + MongoDB)
# ─────────────────────────────────────────────────────────────────────────────
#  text / buttons : WHERE the emoji layer is active   (legacy settings)
#  premium/normal : WHICH emoji kind is visible       (new settings)
_CFG = {"premium": True, "normal": True, "text": True, "buttons": True}


class _State:
    loaded = False
    retry_at = 0.0
    lock = None
    col = None


_ST = _State()


def _col():
    if _ST.col is None:
        from motor.motor_asyncio import AsyncIOMotorClient
        from config import MONGO_DB_URI
        _ST.col = AsyncIOMotorClient(MONGO_DB_URI)["SHASHA_SQUAD"][SETTINGS_COLLECTION]
    return _ST.col


def _snapshot():
    return {k: bool(_CFG[k]) for k in ("premium", "normal", "text", "buttons")}


async def _ensure_loaded():
    if _ST.loaded or time.monotonic() < _ST.retry_at:
        return
    if _ST.lock is None:
        _ST.lock = asyncio.Lock()
    async with _ST.lock:
        if _ST.loaded:
            return
        try:
            doc = await _col().find_one({"_id": SETTINGS_DOC_ID})
            if doc:
                # old documents only hold text/buttons -> new keys default to True
                for key in ("premium", "normal", "text", "buttons"):
                    _CFG[key] = bool(doc.get(key, True))
            else:
                await _col().update_one(
                    {"_id": SETTINGS_DOC_ID},
                    {"$setOnInsert": _snapshot()},
                    upsert=True,
                )
            _ST.loaded = True
        except Exception:
            _ST.retry_at = time.monotonic() + 30      # DB down: defaults, retry later


async def _save(user_id=None):
    data = _snapshot()
    data["updated_by"] = user_id
    data["updated_at"] = time.time()
    await _col().update_one({"_id": SETTINGS_DOC_ID}, {"$set": data}, upsert=True)


# ─────────────────────────────────────────────────────────────────────────────
#  Detection
#     premium :  _<ID>   <ID>   or bare ID          (unchanged legacy syntax)
#     normal  :  ^<EMOJI>
# ─────────────────────────────────────────────────────────────────────────────
_PREMIUM, _NORMAL = 1, 2

_D = r"[0-9]{%d,%d}" % (MIN_DIGITS, MAX_DIGITS)
_BARE_GUARD_L = r"(?<![\w\-./:@#])"
_BARE_GUARD_R = r"(?!\w|\.[0-9])"

# legacy premium-only pattern (kept for compatibility)
_ID_RE = re.compile(r"_?<(%s)>|%s(%s)%s" % (_D, _BARE_GUARD_L, _D, _BARE_GUARD_R))

# combined pattern: group1 = normal emoji, group2 = <ID>, group3 = bare ID
_ANY_RE = re.compile(
    r"\^<([^<>\s]{1,%d})>|_?<(%s)>|%s(%s)%s"
    % (NORMAL_MAX_LEN, _D, _BARE_GUARD_L, _D, _BARE_GUARD_R)
)
_QUICK = re.compile(r"[0-9]{%d}" % MIN_DIGITS)
_I64 = 2 ** 63


def _has_marker(text):
    return "^<" in text or bool(_QUICK.search(text))


def _valid_normal(s):
    """`^<..>` may hold any non-empty, non-whitespace content - Unicode symbols
    (▷ ↺ ‣‣I ▢ 🎵) AND plain ASCII words / symbols (II, PLAY, PAUSE, >> ...)."""
    return bool(s) and not s.isspace()


@functools.lru_cache(maxsize=2048)
def _find(text):
    """Premium markers only:  ((start, end, emoji_id), ...)"""
    out = []
    for m in _ID_RE.finditer(text):
        v = int(m.group(1) or m.group(2))
        if 0 < v < _I64:
            out.append((m.start(), m.end(), v))
    return tuple(out)


@functools.lru_cache(maxsize=2048)
def _find_all(text):
    """Both kinds, in text order:  ((start, end, kind, value), ...)
    kind == _PREMIUM -> value is the int emoji id
    kind == _NORMAL  -> value is the Unicode emoji string"""
    out = []
    for m in _ANY_RE.finditer(text):
        if m.group(1) is not None:
            if _valid_normal(m.group(1)):
                out.append((m.start(), m.end(), _NORMAL, m.group(1)))
            continue
        v = int(m.group(2) or m.group(3))
        if 0 < v < _I64:
            out.append((m.start(), m.end(), _PREMIUM, v))
    return tuple(out)


def _u16(s):
    return len(s) if s.isascii() else len(s.encode("utf-16-le")) // 2


def _blank(s):
    # BLANK is only ever a *message* fallback (Telegram rejects an empty message);
    # it is never produced for buttons.
    return not s or not s.replace(BLANK, "").strip()


# ─────────────────────────────────────────────────────────────────────────────
#  TEXT  →  MessageEntityCustomEmoji  (+ normal emoji as plain text)
# ─────────────────────────────────────────────────────────────────────────────
_ENTITY_OK = hasattr(raw.types, "MessageEntityCustomEmoji")
_NO_REWRITE = tuple(getattr(raw.types, n) for n in ("MessageEntityCode", "MessageEntityPre")
                    if hasattr(raw.types, n))


def _map(pos, edits):
    """Map an old UTF-16 position to the new text.
    edits = [(old_start, old_end, new_len), ...] sorted ascending."""
    shift = 0
    for s, e, n in edits:
        if pos <= s:
            break
        if pos >= e:
            shift += n - (e - s)
            continue
        return s + shift + min(pos - s, n)          # position falls inside a marker
    return pos + shift


def _rewrite(text, entities, animate, normal, ph=None, icon_slots=0, allow_empty=False):
    """Core renderer.
    animate     : premium markers -> placeholder + entity (False: removed)
    normal      : normal markers  -> the emoji itself      (False: removed)
    icon_slots  : buttons only - how many premium markers are rendered by the
                  button's custom-emoji icon instead of by a placeholder
    allow_empty : buttons only - an empty result stays EMPTY (no BLANK padding)
                  and the result is stripped of edge spaces
    A normal marker written directly after a premium marker that is actually
    rendered is that premium emoji's fallback and is dropped (never shown twice).
    Returns (new_text, new_entities, premium_count) or None if nothing changed."""
    if not text or not _has_marker(text):
        return None
    matches = _find_all(text)
    if not matches:
        return None
    if ph is None:
        ph = PLACEHOLDER if (animate and _ENTITY_OK) else ""
    ph16 = _u16(ph)

    code = [(e.offset, e.offset + e.length) for e in (entities or []) if isinstance(e, _NO_REWRITE)]

    out, edits, found = [], [], []
    pos = old16 = new16 = 0
    tail = ""                                   # last char written to the output so far
    pair_end = -1                               # end of a rendered premium marker (its fallback follows)
    for s, e, kind, val in matches:
        seg = text[pos:s]
        seg16 = _u16(seg)
        s16 = old16 + seg16
        if seg:
            tail = seg[-1]
        keep16 = _u16(text[s:e])
        if code and any(a <= s16 and s16 + keep16 <= b for a, b in code):
            out.append(text[pos:e])             # inside code/pre: leave as written
            old16, new16, pos = s16 + keep16, new16 + seg16 + keep16, e
            tail = text[e - 1]
            pair_end = -1
            continue
        if kind == _NORMAL:
            rep = val if normal else ""
            if s == pair_end:                   # fallback of a rendered premium emoji
                rep = ""
            pair_end = -1
        else:
            rep = ph
            if ph:
                pair_end = e
            elif icon_slots > 0:                # rendered as the button's custom-emoji icon
                icon_slots -= 1
                pair_end = e
            else:
                pair_end = -1
        e_end = e
        # a removed marker eats ONE following space when it sits at the start of the
        # text / a line / right after a space (also chains over adjacent markers)
        if not rep and text[e:e + 1] == " " and (tail == "" or tail in " \n"):
            e_end = e + 1
        m16 = _u16(text[s:e_end])
        e16 = s16 + m16
        rep16 = _u16(rep)
        out.append(seg)
        out.append(rep)
        edits.append((s16, e16, rep16))
        if rep:
            tail = rep[-1]
            if kind == _PREMIUM:
                found.append((new16 + seg16, rep16, val))
        old16, new16, pos = e16, new16 + seg16 + rep16, e_end
    if not edits:
        return None
    out.append(text[pos:])
    new_text = "".join(out)
    if allow_empty:                                         # button: no padding, no edge spaces
        new_text = new_text.strip(" ")
        if not new_text:
            return "", None, 0
    elif _blank(new_text):                                  # never send an empty message
        return BLANK, None, 0

    new_entities = []
    for ent in entities or []:
        o, l = ent.offset, ent.length
        no, ne = _map(o, edits), _map(o + l, edits)
        if ne - no <= 0:
            continue
        if (no, ne - no) != (o, l):
            ent = copy.copy(ent)
            ent.offset, ent.length = no, ne - no
        new_entities.append(ent)
    for off, ln, v in found:
        new_entities.append(raw.types.MessageEntityCustomEmoji(offset=off, length=ln, document_id=v))
    if found:
        new_entities.sort(key=lambda x: x.offset)
    return new_text, (new_entities if new_entities else entities), len(found)


def _rewrite_text(text, entities, animate, normal=True, ph=None):
    """Backward-compatible wrapper -> (new_text, new_entities) or None."""
    res = _rewrite(text, entities, animate, normal, ph)
    return (res[0], res[1]) if res else None


def _plain(text, normal=True):
    """Plain-text surfaces (no entities): premium removed, normal per setting."""
    if not text or not isinstance(text, str) or not _has_marker(text):
        return text
    res = _rewrite(text, None, False, normal)
    return res[0] if res else text


def _cls(path):
    cur = raw
    try:
        for p in path.split("."):
            cur = getattr(cur, p)
        return cur
    except AttributeError:
        return None


_TEXT_FUNCS = {c for c in (
    _cls("functions.messages.SendMessage"),
    _cls("functions.messages.EditMessage"),
    _cls("functions.messages.SendMedia"),
    _cls("functions.messages.EditInlineBotMessage"),
) if c}
_MULTI = _cls("functions.messages.SendMultiMedia")
_INLINE_RESULTS = _cls("functions.messages.SetInlineBotResults")
_CB_ANSWER = _cls("functions.messages.SetBotCallbackAnswer")
_HANDLED = frozenset(c for c in (*_TEXT_FUNCS, _MULTI, _INLINE_RESULTS, _CB_ANSWER) if c)


def _text_objects(query):
    cls = type(query)
    if cls in _TEXT_FUNCS:
        yield query
    elif cls is _MULTI:
        yield from (query.multi_media or [])
    elif cls is _INLINE_RESULTS:
        for r in query.results or []:
            sm = getattr(r, "send_message", None)
            if sm is not None and hasattr(sm, "message") and hasattr(sm, "entities"):
                yield sm


def _set_attr(obj, name, value, changed):
    """Set an attribute and remember how to undo it."""
    old = getattr(obj, name)
    changed.append(lambda o=obj, n=name, v=old: setattr(o, n, v))
    setattr(obj, name, value)


def _rewrite_query(query, changed, force_plain=False):
    """Rewrite the request in place; every change is recorded in `changed` as an
    undo-callable.  Returns the number of premium emojis written."""
    cfg = _snapshot()                                    # one consistent view per request
    animate = cfg["text"] and cfg["premium"] and not force_plain
    normal = cfg["text"] and cfg["normal"]
    premium_used = 0

    if type(query) is _CB_ANSWER:
        msg = getattr(query, "message", None)
        new = _plain(msg, normal) if msg else msg
        if new != msg:
            _set_attr(query, "message", new, changed)
        return 0

    for obj in _text_objects(query):
        res = _rewrite(obj.message, obj.entities, animate, normal)
        if res:
            _set_attr(obj, "message", res[0], changed)
            _set_attr(obj, "entities", res[1], changed)
            premium_used += res[2]

    if type(query) is _INLINE_RESULTS:                   # title / description are plain text
        for r in query.results or []:
            for attr in ("title", "description"):
                v = getattr(r, attr, None)
                if isinstance(v, str) and v:
                    new = _plain(v, normal)
                    if new != v:
                        _set_attr(r, attr, new, changed)
    return premium_used


def _restore(changed):
    for undo in reversed(changed):
        try:
            undo()
        except Exception:
            pass
    changed.clear()


def _strip_raw_icons(query, changed):
    """Fallback only: remove icon styles from the raw (request-local) buttons."""
    any_changed = False
    for row in getattr(getattr(query, "reply_markup", None), "rows", None) or []:
        for b in getattr(row, "buttons", None) or []:
            st = getattr(b, "style", None)
            if st is not None and getattr(st, "icon", None) is not None:
                _set_attr(st, "icon", None, changed)
                any_changed = True
                if _blank(getattr(b, "text", "")):
                    _set_attr(b, "text", ICON_FALLBACK_TEXT, changed)
    return any_changed


def _fill_blank_buttons(query, changed):
    """Fallback only (Telegram refused an empty button text): give icon-only raw
    buttons the smallest legitimate visible text, KEEPING their custom-emoji icon."""
    any_changed = False
    for row in getattr(getattr(query, "reply_markup", None), "rows", None) or []:
        for b in getattr(row, "buttons", None) or []:
            if _blank(getattr(b, "text", "")):
                _set_attr(b, "text", ICON_FALLBACK_TEXT, changed)
                any_changed = True
    return any_changed


_RETRY_WORDS = ("ENTIT", "DOCUMENT_INVALID", "PREMIUM", "EMOJI", "ICON", "STYLE", "STICKER",
                "BUTTON_TEXT")


def _emoji_related(exc):
    s = (getattr(exc, "ID", None) or str(exc)).upper()
    return any(w in s for w in _RETRY_WORDS)


_orig_invoke = getattr(Client.invoke, "_orig", Client.invoke)


async def _invoke(self, query, *args, **kwargs):
    if type(query) not in _HANDLED:
        return await _orig_invoke(self, query, *args, **kwargs)

    changed = []
    premium_used = 0
    try:
        if not _ST.loaded:
            await _ensure_loaded()
        premium_used = _rewrite_query(query, changed)
    except Exception:
        _restore(changed)
        premium_used = 0

    try:
        try:
            return await _orig_invoke(self, query, *args, **kwargs)
        except RPCError as exc:
            if not _emoji_related(exc):
                raise
            _restore(changed)                           # back to the pristine request
            btn_text_err = "BUTTON_TEXT" in (getattr(exc, "ID", None) or str(exc)).upper()
            try:
                if btn_text_err:
                    # empty icon-only button text refused: keep the icons, add minimal text
                    _rewrite_query(query, changed)
                    stripped = _fill_blank_buttons(query, changed)
                else:
                    _rewrite_query(query, changed, force_plain=True)
                    stripped = _strip_raw_icons(query, changed)
            except Exception:
                _restore(changed)
                raise exc
            if not premium_used and not stripped:
                _restore(changed)
                raise
            return await _orig_invoke(self, query, *args, **kwargs)      # one plain retry
    finally:
        _restore(changed)                               # request objects are never left modified


# ─────────────────────────────────────────────────────────────────────────────
#  INLINE BUTTONS  →  icon_custom_emoji_id  /  plain text emoji
# ─────────────────────────────────────────────────────────────────────────────
_ICON_OK = "icon_custom_emoji_id" in inspect.signature(InlineKeyboardButton.__init__).parameters


def _button_view(text, icon):
    """-> (button_text, icon_custom_emoji_id).  Markers are REMOVED, never masked:
    an icon-only button simply gets an empty text beside its custom-emoji icon."""
    text = text or ""
    cfg = _snapshot()
    on = cfg["buttons"]
    matches = _find_all(text) if (text and _has_marker(text)) else ()

    new_icon = None
    if on and cfg["premium"] and _ICON_OK:
        if icon is not None:
            new_icon = icon
        else:
            ids = [m[3] for m in matches if m[2] == _PREMIUM]
            new_icon = ids[0] if ids else None

    clean = text
    if matches:
        has_premium = any(m[2] == _PREMIUM for m in matches)
        slots = 1 if (new_icon is not None and has_premium) else 0
        res = _rewrite(text, None, False, on and cfg["normal"], ph="",
                       icon_slots=slots, allow_empty=True)
        if res:
            clean = res[0]

    if new_icon is not None:
        if _blank(clean):
            clean = ""                                   # icon-only: no padding characters
    elif _blank(clean):
        clean = ICON_FALLBACK_TEXT                       # Telegram needs a non-empty label
    return clean, new_icon


def _prepare_button(btn):
    try:
        text = btn.text
        icon = getattr(btn, "icon_custom_emoji_id", None) if _ICON_OK else None
        has_markers = isinstance(text, str) and _has_marker(text) and bool(_find_all(text))
        if not has_markers and icon is None:
            return btn
        new_text, new_icon = _button_view(text if isinstance(text, str) else "", icon)
        if new_text == text and new_icon == icon:
            return btn
        c = copy.copy(btn)                      # plugin's own button object is never mutated
        c.text = new_text
        if _ICON_OK:
            c.icon_custom_emoji_id = new_icon
        return c
    except Exception:
        return btn


_orig_btn_write = getattr(InlineKeyboardButton.write, "_orig", InlineKeyboardButton.write)
if inspect.iscoroutinefunction(_orig_btn_write):
    async def _btn_write(self, *a, **kw):
        return await _orig_btn_write(_prepare_button(self), *a, **kw)
else:
    def _btn_write(self, *a, **kw):
        return _orig_btn_write(_prepare_button(self), *a, **kw)


def _install():
    """Always points to the ORIGINAL methods, so a re-import never stacks wrappers."""
    _invoke._animemoji = True
    _invoke._orig = _orig_invoke
    Client.invoke = _invoke
    _btn_write._animemoji = True
    _btn_write._orig = _orig_btn_write
    InlineKeyboardButton.write = _btn_write


_install()

try:
    asyncio.get_running_loop().create_task(_ensure_loaded())   # load at startup if a loop exists
except RuntimeError:
    pass                                                        # else lazy-load before first send


# ─────────────────────────────────────────────────────────────────────────────
#  /animemoji
# ─────────────────────────────────────────────────────────────────────────────
async def _authorized(client, message):
    """ADMINS_ID (config) anywhere, or the group owner inside a group."""
    user = message.from_user
    if not user:
        return False
    if user.id in ADMINS_ID:
        return True
    if message.chat and message.chat.type.name in ("GROUP", "SUPERGROUP"):
        try:
            member = await client.get_chat_member(message.chat.id, user.id)
            return member.status == ChatMemberStatus.OWNER
        except Exception:
            return False
    return False


_VALUES = {"on": True, "enable": True, "enabled": True, "1": True,
           "off": False, "disable": False, "disabled": False, "0": False}
_SCOPES = {"text": "text", "message": "text", "messages": "text", "msg": "text",
           "buttons": "buttons", "button": "buttons", "inline": "buttons", "btn": "buttons"}
_PREMIUM_WORDS = {"premium", "custom", "animated", "anim", "prem"}
_NORMAL_WORDS = {"normal", "unicode", "plain", "norm"}
_BOTH_WORDS = {"both", "all"}
_NONE_WORDS = {"none", "hide", "hidden"}


def _st(v):
    return "🟢 ON" if v else "🔴 OFF"


def _mode_name(p, n):
    if p and n:
        return "Both (Premium + Normal)"
    if p:
        return "Premium only"
    if n:
        return "Normal only"
    return "None (all emojis hidden)"


def _status():
    c = _snapshot()
    t, b, p, n = c["text"], c["buttons"], c["premium"], c["normal"]
    g = "🟢 ON" if (t and b) else ("🔴 OFF" if not (t or b) else "🟡 PARTIAL")
    out = (
        "<b>✨ Emoji Control</b>\n\n"
        f"• <b>Global emoji status:</b> {g}\n"
        f"• <b>Premium Custom Emoji:</b> {_st(p)}\n"
        f"• <b>Normal Unicode Emoji:</b> {_st(n)}\n"
        f"• <b>Message processing:</b> {_st(t)}\n"
        f"• <b>Inline button processing:</b> {_st(b)}\n"
        f"• <b>Active mode:</b> {_mode_name(p, n)}\n"
    )
    if not (t or b):
        out += "\n⚠️ Message and button processing are OFF - use <code>/animemoji on</code>\n"
    out += (
        "\n<code>/animemoji premium</code> - premium only\n"
        "<code>/animemoji normal</code> - normal only\n"
        "<code>/animemoji both</code> - both\n"
        "<code>/animemoji none</code> - hide both\n"
        "<code>/animemoji premium on|off</code>\n"
        "<code>/animemoji normal on|off</code>\n"
        "<code>/animemoji on|off</code>\n"
        "<code>/animemoji text on|off</code>\n"
        "<code>/animemoji buttons on|off</code>"
    )
    return out


def _parse_args(args):
    """-> dict of new values, or None when the usage is invalid."""
    new = {}
    if len(args) == 1:
        a = args[0]
        if a in _VALUES:                                  # legacy master switch
            v = _VALUES[a]
            new["text"] = new["buttons"] = v
            if v and not (_CFG["premium"] or _CFG["normal"]):
                new["premium"] = True                     # legacy "on" = emojis visible again
        elif a in _PREMIUM_WORDS:
            new["premium"], new["normal"] = True, False
        elif a in _NORMAL_WORDS:
            new["premium"], new["normal"] = False, True
        elif a in _BOTH_WORDS:
            new["premium"] = new["normal"] = True
        elif a in _NONE_WORDS:
            new["premium"] = new["normal"] = False
        else:
            return None
    elif len(args) == 2 and args[1] in _VALUES:
        scope, v = args[0], _VALUES[args[1]]
        if scope in _SCOPES:
            new[_SCOPES[scope]] = v
        elif scope in _PREMIUM_WORDS:
            new["premium"] = v
        elif scope in _NORMAL_WORDS:
            new["normal"] = v
        else:
            return None
    else:
        return None
    return new


@app.on_message(filters.command("animemoji"))
async def animemoji_cmd(client, message):
    if not await _authorized(client, message):
        return await message.reply_text("❌ Access denied. Only group owners and bot admins can use this.")
    uid = message.from_user.id

    await _ensure_loaded()
    args = [a.lower() for a in message.command[1:]]

    if not args or args == ["status"]:
        return await message.reply_text(_status(), parse_mode=ParseMode.HTML)

    new = _parse_args(args)
    if new is None:
        return await message.reply_text("⚠️ Invalid usage.\n\n" + _status(), parse_mode=ParseMode.HTML)

    _CFG.update(new)                                      # RAM first: effective immediately

    note = ""
    try:
        await _save(uid)
        _ST.loaded = True
    except Exception:
        note = "\n\n⚠️ Applied now, but could not be saved to the database (will reset on restart)."

    await message.reply_text("✅ Updated.\n\n" + _status() + note, parse_mode=ParseMode.HTML)

__menu__ = "CMD_PRO"
__mod_name__ = "H_B_97"
__help__ = """
_<5940628172021175671>^<🔻> /animemoji ➠ sʜᴏᴡs ᴛʜᴇ ᴄᴜʀʀᴇɴᴛ ᴇᴍᴏᴊɪ sᴛᴀᴛᴜs
_<5940628172021175671>^<🔻> /animemoji premium ➠ ᴘʀᴇᴍɪᴜᴍ ᴀɴɪᴍᴀᴛᴇᴅ ᴇᴍᴏᴊɪs ᴏɴʟʏ (ɴᴏʀᴍᴀʟ ʜɪᴅᴅᴇɴ)
_<5940628172021175671>^<🔻> /animemoji normal ➠ ɴᴏʀᴍᴀʟ ᴜɴɪᴄᴏᴅᴇ ᴇᴍᴏᴊɪs ᴏɴʟʏ (ᴘʀᴇᴍɪᴜᴍ ʜɪᴅᴅᴇɴ)
_<5940628172021175671>^<🔻> /animemoji both ➠ sʜᴏᴡs ʙᴏᴛʜ ᴇᴍᴏᴊɪ ᴛʏᴘᴇs
_<5940628172021175671>^<🔻> /animemoji none ➠ ʜɪᴅᴇs ʙᴏᴛʜ ᴇᴍᴏᴊɪ ᴛʏᴘᴇs
_<5940628172021175671>^<🔻> /animemoji premium on|off ➠ ᴛᴏɢɢʟᴇs ᴘʀᴇᴍɪᴜᴍ ᴇᴍᴏᴊɪs ᴏɴʟʏ
_<5940628172021175671>^<🔻> /animemoji normal on|off ➠ ᴛᴏɢɢʟᴇs ɴᴏʀᴍᴀʟ ᴇᴍᴏᴊɪs ᴏɴʟʏ
_<5940628172021175671>^<🔻> /animemoji on ➠ ᴇɴᴀʙʟᴇs ᴇᴍᴏᴊɪ ᴘʀᴏᴄᴇssɪɴɢ ɪɴ ᴍᴇssᴀɢᴇs ᴀɴᴅ ʙᴜᴛᴛᴏɴs
_<5940628172021175671>^<🔻> /animemoji off ➠ ᴅɪsᴀʙʟᴇs ᴇᴍᴏᴊɪ ᴘʀᴏᴄᴇssɪɴɢ ᴇᴠᴇʀʏᴡʜᴇʀᴇ
_<5940628172021175671>^<🔻> /animemoji text on|off ➠ ᴛᴏɢɢʟᴇs ᴇᴍᴏᴊɪs ɪɴ ᴍᴇssᴀɢᴇs ᴏɴʟʏ
_<5940628172021175671>^<🔻> /animemoji buttons on|off ➠ ᴛᴏɢɢʟᴇs ᴇᴍᴏᴊɪs ɪɴ ɪɴʟɪɴᴇ ʙᴜᴛᴛᴏɴs ᴏɴʟʏ
"""
