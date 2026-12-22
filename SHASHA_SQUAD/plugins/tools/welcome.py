# SHASHA_SQUAD/plugins/tools/welcome.py

import os
import json
import math
import time
import uuid
import socket
import html as _html
import asyncio
import unicodedata
import urllib.error
import urllib.request
from logging import getLogger

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageChops,
    ImageFilter,
    ImageOps,
    features,
)
from pyrogram import filters, enums
from pyrogram.enums import ChatMemberStatus
from pyrogram.types import (
    ChatMemberUpdated,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from SHASHA_SQUAD import app

try:
    from config import BOT_TOKEN as _CONFIG_BOT_TOKEN
except Exception:
    _CONFIG_BOT_TOKEN = None

LOGGER = getLogger(__name__)

# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

ASSETS_DIR = "SHASHA_SQUAD/assets/shasha"
FONT_DIR = f"{ASSETS_DIR}/fonts"
DEFAULT_PIC = "SHASHA_SQUAD/assets/upic.png"

# first existing file is used as the welcome template
# (use the new wel2.png with the "U.Name" label)
BACKGROUND_CANDIDATES = [
    f"{ASSETS_DIR}/wel2.png",
    f"{ASSETS_DIR}/hb-welcome.jpg",
]

os.makedirs("downloads", exist_ok=True)
os.makedirs(FONT_DIR, exist_ok=True)

# welcome message auto-delete delay (seconds)
WELCOME_DELETE_AFTER = 3600  # 1 hour

# final image max width (keeps upload small & fast)
OUTPUT_MAX_WIDTH = 1920

# ---------------------------------------------------------
# TEMPLATE LAYOUT
# All numbers are measured on a 2576 x 1338 reference image
# and are scaled automatically to the real template size.
# ---------------------------------------------------------

REF_W = 2576

# Profile-picture frame (the black circle inside the red ring).
# These are the MEASURED values for the template. When FRAME_AUTODETECT
# is True the code re-measures the circle from the template itself
# (so a different wel2.png still fits) and only falls back to these
# numbers if detection fails.
FRAME_CENTER = (620, 609)
FRAME_RADIUS = 360
FRAME_AUTODETECT = True

# text rows: (value start x, text BASELINE y)
# The value starts right after each label (Name / Id / U.Name).
ROW_NAME = (1745, 969)
ROW_ID = (1608, 1094)
ROW_USERNAME = (1877, 1217)   # label is "U.Name" (shorter), so it starts earlier

TEXT_MAX_RIGHT = 2290      # right limit of the text inside the bars
TEXT_BASE_SIZE = 66        # starting font size (auto shrinks to fit)
TEXT_MIN_SIZE = 30

# theme colours (silver metallic text + red glow)
TEXT_TOP_COLOR = (255, 255, 255)
TEXT_BOTTOM_COLOR = (170, 172, 182)
TEXT_STROKE_COLOR = (20, 0, 0)
TEXT_GLOW_COLOR = (255, 25, 25)

# ---------------------------------------------------------
# FONTS (fallback chain for fancy / multi-language names)
# ---------------------------------------------------------

_NOTO = "https://github.com/notofonts/notofonts.github.io/raw/main/fonts"
_NOTO_MIRROR = "https://cdn.jsdelivr.net/gh/notofonts/notofonts.github.io@main/fonts"

_FONT_PATHS = {
    "NotoSans-BoldItalic.ttf": "NotoSans/hinted/ttf/NotoSans-BoldItalic.ttf",
    "NotoSans-Bold.ttf": "NotoSans/hinted/ttf/NotoSans-Bold.ttf",
    "NotoSansMath-Regular.ttf": "NotoSansMath/hinted/ttf/NotoSansMath-Regular.ttf",
    "NotoSansSymbols2-Regular.ttf": "NotoSansSymbols2/hinted/ttf/NotoSansSymbols2-Regular.ttf",
    "NotoSansSymbols-Regular.ttf": "NotoSansSymbols/hinted/ttf/NotoSansSymbols-Regular.ttf",
    "NotoSansTamil-Bold.ttf": "NotoSansTamil/hinted/ttf/NotoSansTamil-Bold.ttf",
    "NotoSansDevanagari-Bold.ttf": "NotoSansDevanagari/hinted/ttf/NotoSansDevanagari-Bold.ttf",
    "NotoSansArabic-Bold.ttf": "NotoSansArabic/hinted/ttf/NotoSansArabic-Bold.ttf",
    "NotoSansBengali-Bold.ttf": "NotoSansBengali/hinted/ttf/NotoSansBengali-Bold.ttf",
    "NotoSansTelugu-Bold.ttf": "NotoSansTelugu/hinted/ttf/NotoSansTelugu-Bold.ttf",
    "NotoSansMalayalam-Bold.ttf": "NotoSansMalayalam/hinted/ttf/NotoSansMalayalam-Bold.ttf",
    "NotoSansKannada-Bold.ttf": "NotoSansKannada/hinted/ttf/NotoSansKannada-Bold.ttf",
    "NotoSansThai-Bold.ttf": "NotoSansThai/hinted/ttf/NotoSansThai-Bold.ttf",
}

# name -> list of urls (first one that works is used)
FONT_SOURCES = {
    name: [f"{_NOTO}/{rel}", f"{_NOTO_MIRROR}/{rel}"]
    for name, rel in _FONT_PATHS.items()
}

# at least ONE of these must exist for Latin names to render
_CORE_FONTS = ("NotoSans-Bold.ttf", "NotoSans-BoldItalic.ttf")

# last-resort marker: Pillow's built-in scalable font
_BUILTIN = "__builtin__"

# order matters: first font that has the glyph is used.
# Put your own stylish font at  SHASHA_SQUAD/assets/shasha/fonts/Stylish.ttf
# (optional) and it automatically becomes the danger font.
FONT_CHAIN = [
    f"{FONT_DIR}/Stylish.ttf",
    f"{FONT_DIR}/NotoSans-BoldItalic.ttf",
    f"{FONT_DIR}/NotoSans-Bold.ttf",
    f"{ASSETS_DIR}/ArialReg.TTF",
    f"{FONT_DIR}/NotoSansMath-Regular.ttf",
    f"{FONT_DIR}/NotoSansSymbols2-Regular.ttf",
    f"{FONT_DIR}/NotoSansSymbols-Regular.ttf",
    f"{FONT_DIR}/NotoSansTamil-Bold.ttf",
    f"{FONT_DIR}/NotoSansDevanagari-Bold.ttf",
    f"{FONT_DIR}/NotoSansArabic-Bold.ttf",
    f"{FONT_DIR}/NotoSansBengali-Bold.ttf",
    f"{FONT_DIR}/NotoSansTelugu-Bold.ttf",
    f"{FONT_DIR}/NotoSansMalayalam-Bold.ttf",
    f"{FONT_DIR}/NotoSansKannada-Bold.ttf",
    f"{FONT_DIR}/NotoSansThai-Bold.ttf",
    # optional: drop a CJK font here for Chinese / Japanese / Korean names
    f"{FONT_DIR}/NotoSansCJK-Bold.ttc",
    f"{FONT_DIR}/NotoSansCJKsc-Bold.otf",
    # system fallbacks
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]

# use libraqm (proper Tamil/Hindi/Arabic shaping) when available
try:
    _LAYOUT = 1 if features.check("raqm") else 0
except Exception:
    _LAYOUT = 0

_font_cache = {}
_cov_cache = {}
_notdef_cache = {}
_fonts_ready = False
_fonts_lock = None


def _download_one(name, urls):
    path = os.path.join(FONT_DIR, name)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return True
    for url in urls:
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
            )
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            if len(data) > 1000 and data[:4] in (
                b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf"
            ):
                with open(path, "wb") as f:
                    f.write(data)
                return True
            LOGGER.warning(f"Font {name}: bad data from {url}")
        except Exception as e:
            LOGGER.warning(f"Font download failed for {name} ({url}): {e}")
    return False


def _download_fonts():
    ok = 0
    for name, urls in FONT_SOURCES.items():
        if _download_one(name, urls):
            ok += 1
    LOGGER.info(f"Welcome fonts ready: {ok}/{len(FONT_SOURCES)}")


def _core_font_exists():
    return any(
        os.path.exists(os.path.join(FONT_DIR, n))
        and os.path.getsize(os.path.join(FONT_DIR, n)) > 1000
        for n in _CORE_FONTS
    )


async def ensure_fonts():
    """Download missing fonts (runs in a thread, never blocks the bot).
    Retries on the next welcome if the core font is still missing."""
    global _fonts_ready, _fonts_lock
    if _fonts_ready:
        return
    if _fonts_lock is None:
        _fonts_lock = asyncio.Lock()
    async with _fonts_lock:
        if _fonts_ready:
            return
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, _download_fonts)
        # only stop retrying once the core font is really there
        _fonts_ready = _core_font_exists()
        if not _fonts_ready:
            LOGGER.error(
                "Welcome: core Noto font missing - using built-in fallback font."
            )


def _get_font(path, size):
    key = (path, int(size))
    if key not in _font_cache:
        font = None
        if path == _BUILTIN:
            try:
                font = ImageFont.load_default(int(size))  # Pillow >= 10.1
            except Exception:
                font = None
        else:
            try:
                font = ImageFont.truetype(path, int(size), layout_engine=_LAYOUT)
            except Exception:
                try:
                    font = ImageFont.truetype(path, int(size))
                except Exception:
                    font = None
        _font_cache[key] = font
    return _font_cache[key]


def _available_fonts():
    fonts = [p for p in FONT_CHAIN if os.path.exists(p)]
    fonts.append(_BUILTIN)  # always have something to draw with
    return fonts


def _ink(font, ch):
    """Draw one character on a small canvas -> (has_ink, raw bytes)."""
    im = Image.new("L", (160, 160), 0)
    ImageDraw.Draw(im).text((30, 30), ch, font=font, fill=255)
    return im.getbbox() is not None, im.tobytes()


def _has_glyph(path, ch):
    """True when `path` really contains a glyph for `ch` (not a blank/box)."""
    key = (path, ch)
    if key in _cov_cache:
        return _cov_cache[key]

    ok = False
    font = _get_font(path, 40)
    if font is not None:
        try:
            if path not in _notdef_cache:
                try:
                    _notdef_cache[path] = _ink(font, "\uFFFF")[1]
                except Exception:
                    _notdef_cache[path] = None
            has_ink, data = _ink(font, ch)
            if has_ink:
                nd = _notdef_cache[path]
                ok = not (nd is not None and data == nd)
        except Exception:
            ok = False

    _cov_cache[key] = ok
    return ok


def _build_runs(text):
    """Split text into runs [(font_path, text)], one font per run."""
    fonts = _available_fonts()
    runs = []

    for ch in text:
        if ch in ("\ufe0e", "\ufe0f"):  # variation selectors
            continue

        cat = unicodedata.category(ch)
        sticky = (
            ch.isspace()
            or cat.startswith("M")
            or ch in ("\u200d", "\u200c")
        )

        if sticky and runs:
            runs[-1][1] += ch
            continue

        chosen = None
        for p in fonts:
            if _has_glyph(p, ch):
                chosen = p
                break

        if chosen is None:
            continue  # unsupported glyph -> skip instead of showing a box

        if runs and runs[-1][0] == chosen:
            runs[-1][1] += ch
        else:
            runs.append([chosen, ch])

    return [(p, t) for p, t in runs]


def _measure(runs, size):
    total = 0.0
    asc = 0
    desc = 0
    for path, txt in runs:
        f = _get_font(path, size)
        if f is None:
            continue
        total += f.getlength(txt)
        a, d = f.getmetrics()
        asc = max(asc, a)
        desc = max(desc, d)
    return total, asc, desc


def render_text_layer(text, base_size, max_width, min_size):
    """
    Renders fancy text with fallback fonts, silver gradient fill,
    dark outline and red glow.

    Returns (RGBA layer, origin_x, baseline_y):
      origin_x   = x inside the layer where the first glyph starts
      baseline_y = y inside the layer of the text baseline
    so the caller can place the text exactly.
    """
    text = unicodedata.normalize("NFC", str(text)).strip() or "-"

    size = int(base_size)
    runs = _build_runs(text)

    if not runs:
        runs = _build_runs("-")

    width, asc, desc = _measure(runs, size)

    # shrink to fit
    while width > max_width and size > min_size:
        size -= 2
        width, asc, desc = _measure(runs, size)

    # still too long -> truncate with ellipsis
    while width > max_width and len(text) > 1:
        text = text[:-1].rstrip()
        runs = _build_runs(text + "…")
        width, asc, desc = _measure(runs, size)

    if not runs:
        runs = _build_runs("-")
        width, asc, desc = _measure(runs, size)

    pad = int(size * 0.5)
    stroke = max(2, int(size * 0.07))

    lw = int(width) + pad * 2 + stroke * 2
    lh = asc + desc + pad * 2

    fill_mask = Image.new("L", (lw, lh), 0)
    stroke_mask = Image.new("L", (lw, lh), 0)
    fd = ImageDraw.Draw(fill_mask)
    sd = ImageDraw.Draw(stroke_mask)

    origin_x = pad + stroke
    baseline = pad + asc
    x = float(origin_x)

    for path, txt in runs:
        f = _get_font(path, size)
        if f is None:
            continue
        fd.text((x, baseline), txt, font=f, fill=255, anchor="ls")
        sd.text(
            (x, baseline),
            txt,
            font=f,
            fill=255,
            anchor="ls",
            stroke_width=stroke,
            stroke_fill=255,
        )
        x += f.getlength(txt)

    # red glow
    glow_alpha = stroke_mask.filter(ImageFilter.GaussianBlur(size * 0.22))
    glow_alpha = ImageChops.add(glow_alpha, glow_alpha)
    glow_alpha = ImageChops.add(glow_alpha, glow_alpha)

    layer = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (lw, lh), TEXT_GLOW_COLOR + (255,)), (0, 0), glow_alpha)
    layer.paste(Image.new("RGBA", (lw, lh), TEXT_STROKE_COLOR + (255,)), (0, 0), stroke_mask)

    # silver metallic gradient fill
    grad = Image.linear_gradient("L").resize((lw, lh))
    grad = ImageOps.colorize(grad, black=TEXT_TOP_COLOR, white=TEXT_BOTTOM_COLOR)
    layer.paste(grad.convert("RGBA"), (0, 0), fill_mask)

    return layer, origin_x, baseline


# ---------------------------------------------------------

class WelDatabase:
    """Stores chats where welcome messages are DISABLED."""

    def __init__(self):
        self.data = {}

    async def find_one(self, chat_id):
        return chat_id in self.data

    async def add_wlcm(self, chat_id):
        if chat_id not in self.data:
            self.data[chat_id] = {"state": "off"}

    async def rm_wlcm(self, chat_id):
        if chat_id in self.data:
            del self.data[chat_id]


wlcm = WelDatabase()


# ---------------------------------------------------------

class temp:
    ME = None
    CURRENT = 2
    CANCEL = False
    MELCOW = {}   # "welcome-<chat_id>" -> [message_id, ...]
    U_NAME = None
    B_NAME = None


# ---------------------------------------------------------
# PROFILE PICTURE FRAME
# ---------------------------------------------------------

_frame_cache = {}


def _is_bright(p):
    """Ring / badge pixels are bright red or white; the inside is black."""
    r, g, b = p[0], p[1], p[2]
    return r > 96 or (0.3 * r + 0.59 * g + 0.11 * b) > 60


def _cast_rays(px, W, H, cx, cy, n, max_r):
    """Distance from (cx, cy) to the first bright pixel along n rays."""
    radii = []
    for i in range(n):
        a = 2 * math.pi * i / n
        dx, dy = math.cos(a), math.sin(a)
        r = 0
        while r < max_r:
            x = int(cx + dx * r)
            y = int(cy + dy * r)
            if x < 0 or y < 0 or x >= W or y >= H or _is_bright(px[x, y]):
                break
            r += 1
        radii.append(float(r))
    return radii


def _median_filter(vals, k=2):
    n = len(vals)
    out = []
    for i in range(n):
        win = sorted(vals[(i + j) % n] for j in range(-k, k + 1))
        out.append(win[len(win) // 2])
    return out


def _smooth_edge(vals, k):
    """Erode (min filter) then average, so the clip edge has no hard steps."""
    n = len(vals)
    eroded = [min(vals[(i + j) % n] for j in range(-k, k + 1)) for i in range(n)]
    out = []
    for i in range(n):
        avg = sum(eroded[(i + j) % n] for j in range(-k, k + 1)) / (2 * k + 1)
        out.append(min(avg, vals[i]))
    return out


def _locate_frame(background, S):
    """
    Returns (cx, cy, radii, n):
      cx, cy  centre of the black circle in real pixels
      radii   distance to the ring along n evenly spaced rays
              (shorter than the circle where the SHASHA badge cuts into it)
    """
    key = (background.size, FRAME_AUTODETECT)
    if key in _frame_cache:
        return _frame_cache[key]

    W, H = background.size
    px = background.load()

    cx = FRAME_CENTER[0] * S
    cy = FRAME_CENTER[1] * S
    exp_r = FRAME_RADIUS * S
    n = 180
    detected = False

    if FRAME_AUTODETECT:
        try:
            cx0, cy0 = cx, cy
            if not _is_bright(px[int(cx0), int(cy0)]):
                for _ in range(2):
                    radii = _median_filter(
                        _cast_rays(px, W, H, cx0, cy0, n, exp_r * 1.4)
                    )
                    med = sorted(radii)[n // 2]
                    if not (0.8 * exp_r < med < 1.2 * exp_r):
                        raise ValueError("ring not found")
                    # centre = average mid-point of opposite ray pairs
                    sx = sy = cnt = 0
                    for i in range(n // 2):
                        r1, r2 = radii[i], radii[i + n // 2]
                        if abs(r1 - med) < 0.12 * med and abs(r2 - med) < 0.12 * med:
                            a1 = 2 * math.pi * i / n
                            a2 = a1 + math.pi
                            x1 = cx0 + math.cos(a1) * r1
                            y1 = cy0 + math.sin(a1) * r1
                            x2 = cx0 + math.cos(a2) * r2
                            y2 = cy0 + math.sin(a2) * r2
                            sx += (x1 + x2) / 2
                            sy += (y1 + y2) / 2
                            cnt += 1
                    if cnt < 20:
                        raise ValueError("not enough ring points")
                    cx0, cy0 = sx / cnt, sy / cnt
                cx, cy = cx0, cy0
                detected = True
        except Exception as e:
            LOGGER.warning(f"Welcome frame auto-detect failed, using defaults: {e}")

    radii = _median_filter(_cast_rays(px, W, H, cx, cy, n, exp_r * 1.4))

    # perfect-circle radius = median of the good rays
    med = sorted(radii)[n // 2]
    if not detected or not (0.8 * exp_r < med < 1.2 * exp_r):
        med = exp_r
        radii = [exp_r] * n

    # never wider than the circle, never narrower than the real ring
    radii = [min(r, med) for r in radii]

    # soften tiny steps (e.g. under the crown) so the edge looks clean
    radii = _smooth_edge(radii, 3)

    result = (cx, cy, radii, n, med)
    _frame_cache[key] = result
    return result


def _frame_mask(size, cx, cy, radii, n, bleed):
    """Anti-aliased mask of the black area (circle clipped by the badge)."""
    ss = 3
    W, H = size
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = radii[i] + bleed
        pts.append(((cx + math.cos(a) * r) * ss, (cy + math.sin(a) * r) * ss))
    mask = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    return mask.resize((W, H), Image.LANCZOS)


def place_profile_picture(background, pfp_src, S):
    """Fill the whole round frame with the (centre-cropped) profile picture."""
    cx, cy, radii, n, radius = _locate_frame(background, S)
    bleed = max(2.0, 3.0 * S)  # tuck 2-3 px under the glowing ring edge

    diameter = int(round((radius + bleed) * 2))
    pfp = ImageOps.fit(
        pfp_src.convert("RGBA"),
        (diameter, diameter),
        Image.LANCZOS,
        centering=(0.5, 0.5),
    )

    # work on a crop of the template around the frame (fast)
    x0 = int(cx - diameter / 2) - 4
    y0 = int(cy - diameter / 2) - 4
    box_w = diameter + 8
    box_h = diameter + 8

    mask_full = _frame_mask(
        (box_w, box_h), cx - x0, cy - y0, radii, n, bleed
    )

    # keep transparency of PNG avatars, but never let holes show through
    alpha = pfp.split()[-1]
    pfp_rgb = Image.new("RGB", pfp.size, (0, 0, 0))
    pfp_rgb.paste(pfp, (0, 0), alpha)

    layer = Image.new("RGB", (box_w, box_h), (0, 0, 0))
    layer.paste(pfp_rgb, (4, 4))

    background.paste(layer, (x0, y0), mask_full)
    return background


# ---------------------------------------------------------

def _find_background():
    for p in BACKGROUND_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(
        f"Welcome template not found. Put it at one of: {BACKGROUND_CANDIDATES}"
    )


def welcomepic(pic, user, chatname, user_id, uname):

    background = Image.open(_find_background()).convert("RGB")
    W, H = background.size
    S = W / REF_W  # scale factor from reference size

    # ---------------- profile picture ----------------
    try:
        pfp_src = Image.open(pic)
        pfp_src.load()
    except Exception:
        pfp_src = Image.open(DEFAULT_PIC)

    place_profile_picture(background, pfp_src, S)

    # ---------------- text (Name / Id / U.Name) ----------------
    rows = [
        (ROW_NAME, user),
        (ROW_ID, user_id),
        (ROW_USERNAME, uname),
    ]

    for (start_x, baseline_y), value in rows:
        max_w = (TEXT_MAX_RIGHT - start_x) * S
        layer, origin_x, base_in_layer = render_text_layer(
            value,
            base_size=TEXT_BASE_SIZE * S,
            max_width=max_w,
            min_size=TEXT_MIN_SIZE * S,
        )

        # first glyph starts exactly at start_x, baseline sits on baseline_y
        pos_x = int(start_x * S - origin_x)
        pos_y = int(baseline_y * S - base_in_layer)

        background.paste(layer, (pos_x, pos_y), layer)

    # ---------------- save ----------------
    if background.width > OUTPUT_MAX_WIDTH:
        ratio = OUTPUT_MAX_WIDTH / background.width
        background = background.resize(
            (OUTPUT_MAX_WIDTH, int(background.height * ratio)), Image.LANCZOS
        )

    output = f"downloads/welcome_{user_id}_{uuid.uuid4().hex[:10]}.jpg"
    background.save(output, "JPEG", quality=95)

    return output


# ---------------------------------------------------------
# RICH MESSAGE SUPPORT  -  Telegram Bot API 10.1+ (sendRichMessage)
# ---------------------------------------------------------
# The WHOLE welcome is ONE message (a Rich Message):
#
#   [ photo ]
#   [ title design : decor / group name / Welcome ]
#   [ greeting ]
#   [ native 2-column table : left = labels, right = values ]
#   [ bottom decor ]
#   [ buttons : <tg-button-row> inside the same HTML ]
#
# Pyrogram has no rich-message method yet, so the message is sent with a
# direct Bot API call (multipart/form-data; the photo is uploaded in the
# same request through attach:// and referenced as tg://photo?id=welcome).
# Rich messages have NO reply_markup - buttons live inside the HTML.
#
# If the rich message is definitely rejected, a normal single message
# (photo + caption + inline keyboard) is sent instead.

# custom emoji ids used before each label (the fallback emoji is shown if
# a custom emoji cannot be displayed)
EMOJI_NAME = "4970032714938843839"
EMOJI_ID = "4967853603151676186"
EMOJI_USERNAME = "4967667085606912536"
EMOJI_MEMBER = "5032776298733240935"

TOP_DECOR = "☆ . * ● ̧ . ✦ .★°:. ★ * • ○ ° ★"
BOTTOM_DECOR = "☆ . * ● ̧ . ✦ .★°:. ★ * • ○ ° ★"
TABLE_CAPTION = "👑 MEMBER INFORMATION"

BUTTON_NEW_MEMBER = "⌯ ɴᴇᴡ ϻᴇᴍʙᴇʀ ⌯"
BUTTON_KIDNAP = "⌯ ᴋɪᴅɴᴧᴘ ϻᴇ ⌯"

# button colours (danger = red, success = green)
BUTTON_STYLE_NEW_MEMBER = "danger"
BUTTON_STYLE_KIDNAP = "success"


class RichSendError(Exception):
    """The rich message was definitely NOT delivered -> safe to use fallback."""


class RichSendUncertain(Exception):
    """The request may have reached Telegram -> do NOT send a fallback
    (it could create a duplicate welcome)."""


def _get_bot_token():
    token = getattr(app, "bot_token", None) or _CONFIG_BOT_TOKEN
    return str(token) if token else None


def _emoji(emoji_id, fallback="🔻"):
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


def _valid_button_url(url):
    """Rich buttons accept http(s):// and tg:// links only."""
    return isinstance(url, str) and url.lower().startswith(
        ("https://", "http://", "tg://")
    )


def build_welcome_buttons(user):
    """[(text, url, style), ...] - same destinations as before."""
    buttons = [
        (
            BUTTON_NEW_MEMBER,
            f"tg://openmessage?user_id={user.id}",
            BUTTON_STYLE_NEW_MEMBER,
        )
    ]

    bot_username = getattr(app, "username", None)
    if bot_username:
        buttons.append(
            (
                BUTTON_KIDNAP,
                f"https://t.me/{bot_username}?startgroup=true",
                BUTTON_STYLE_KIDNAP,
            )
        )

    return [(t, u, st) for t, u, st in buttons if _valid_button_url(u)]


def build_fallback_markup(buttons):
    """Inline keyboard for the fallback message (colour style when supported)."""
    rows = []
    for text, url, style in buttons:
        try:
            rows.append([InlineKeyboardButton(text, url=url, style=style)])
        except TypeError:
            rows.append([InlineKeyboardButton(text, url=url)])
    return InlineKeyboardMarkup(rows) if rows else None


def build_welcome_rich_html(user, username, count, chat_title, buttons):
    """
    Rich HTML for the single welcome message.
    The photo is referenced as tg://photo?id=welcome and is uploaded with
    the same sendRichMessage call.
    """
    esc = _html.escape

    first_name = esc(user.first_name or "User")
    mention = f'<a href="tg://user?id={user.id}">{first_name}</a>'
    uname = esc(str(username))
    title = esc(str(chat_title or ""))

    try:
        member_count = f"{int(count):,}"
    except Exception:
        member_count = esc(str(count))

    # buttons are part of the rich HTML (rich messages have no reply_markup);
    # all buttons share ONE row, like [ NEW MEMBER ] [ KIDNAP ME ]
    button_html = ""
    if buttons:
        button_html = "<tg-button-row>" + "".join(
            f'<tg-button type="url" style="{esc(style, quote=True)}" '
            f'url="{esc(url, quote=True)}">{esc(text)}</tg-button>'
            for text, url, style in buttons
        ) + "</tg-button-row>"

    return (
        # ---- welcome image ----
        '<img src="tg://photo?id=welcome">'
        # ---- title design ----
        "<blockquote>"
        f"<b>{TOP_DECOR}</b><br><br>"
        f"<b>{title}</b><br><br>"
        "<b>⊰●⊱┈─★ Welcome ★─┈⊰●⊱</b>"
        "</blockquote>"
        # ---- greeting ----
        f"<p>✦ <b>ʜᴇʏ {mention}, ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴏᴜʀ ғᴀᴍɪʟʏ</b> ✦</p>"
        # ---- native two-column table: left = labels, right = values ----
        "<table bordered striped>"
        f"<caption>{TABLE_CAPTION}</caption>"
        "<tr>"
        f'<td align="left">{_emoji(EMOJI_NAME)} <b>Nᴀᴍᴇ</b></td>'
        f'<td align="left"><b>{mention}</b></td>'
        "</tr>"
        "<tr>"
        f'<td align="left">{_emoji(EMOJI_ID)} <b>Iᴅ</b></td>'
        f'<td align="left"><code>{user.id}</code></td>'
        "</tr>"
        "<tr>"
        f'<td align="left">{_emoji(EMOJI_USERNAME)} <b>Usᴇʀɴᴀᴍᴇ</b></td>'
        f'<td align="left"><b>{uname}</b></td>'
        "</tr>"
        "<tr>"
        f'<td align="left">{_emoji(EMOJI_MEMBER)} <b>Mᴇᴍʙᴇʀ</b></td>'
        f'<td align="left"><b>{member_count}</b></td>'
        "</tr>"
        "</table>"
        # ---- bottom decoration ----
        f"<blockquote><b>{BOTTOM_DECOR}</b></blockquote>"
        # ---- buttons (same message) ----
        f"{button_html}"
    )


def _multipart(fields, files):
    """Tiny multipart/form-data encoder -> (body bytes, content-type)."""
    boundary = "----SHASHAWelcome" + os.urandom(8).hex()
    parts = []

    for name, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
            + str(value).encode("utf-8")
            + b"\r\n"
        )

    for name, (filename, data, ctype) in files.items():
        parts.append(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
                f'filename="{filename}"\r\nContent-Type: {ctype}\r\n\r\n'
            ).encode()
            + data
            + b"\r\n"
        )

    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _send_rich_welcome_sync(chat_id, rich_html, photo_path):
    """
    Direct Bot API call: sendRichMessage with the photo uploaded inside it.
    Blocking -> always run it in an executor.
    Returns the new message_id.
    Raises RichSendError (definitely not sent) or RichSendUncertain.
    """
    token = _get_bot_token()
    if not token:
        raise RichSendError("Bot token not available for sendRichMessage")

    try:
        with open(photo_path, "rb") as f:
            photo_bytes = f.read()
    except Exception as e:
        raise RichSendError(f"Cannot read welcome photo: {e}")

    rich_message = {
        "html": rich_html,
        "media": [
            {
                "id": "welcome",
                "media": {"type": "photo", "media": "attach://welcome_photo"},
            }
        ],
    }

    body, ctype = _multipart(
        {
            "chat_id": chat_id,
            "rich_message": json.dumps(rich_message, ensure_ascii=False),
        },
        {"welcome_photo": ("welcome.jpg", photo_bytes, "image/jpeg")},
    )

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendRichMessage",
        data=body,
        headers={"Content-Type": ctype},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode("utf-8")

    except urllib.error.HTTPError as e:
        # Telegram answered with an error -> nothing was sent
        detail = ""
        try:
            detail = e.read().decode("utf-8", "ignore")
        except Exception:
            pass
        raise RichSendError(f"sendRichMessage HTTP {e.code}: {detail}")

    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise RichSendUncertain(f"sendRichMessage timed out: {e}")
        # DNS / connection refused -> the request never reached Telegram
        raise RichSendError(f"sendRichMessage network error: {e}")

    except (socket.timeout, TimeoutError) as e:
        raise RichSendUncertain(f"sendRichMessage timed out: {e}")

    try:
        res = json.loads(raw)
    except Exception as e:
        raise RichSendUncertain(f"sendRichMessage bad response: {e}: {raw[:200]}")

    if not res.get("ok"):
        raise RichSendError(f"sendRichMessage failed: {res}")

    return res["result"]["message_id"]


# ---------------------------------------------------------

async def delete_after(chat_id, message_ids, delay: int = WELCOME_DELETE_AFTER):
    """Delete the welcome message(s) after `delay` seconds."""
    try:
        await asyncio.sleep(delay)
        await app.delete_messages(chat_id, message_ids)
    except Exception as e:
        LOGGER.warning(f"Could not auto-delete welcome message: {e}")


def safe_remove(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


# ---------------------------------------------------------

@app.on_message(filters.command("welcome") & ~filters.private)
async def auto_state(_, message):

    usage = "**Usage:**\n`/welcome on` or `/welcome off`"

    if len(message.command) == 1:
        return await message.reply_text(usage)

    chat_id = message.chat.id

    user = await app.get_chat_member(chat_id, message.from_user.id)

    if user.status not in (
        enums.ChatMemberStatus.ADMINISTRATOR,
        enums.ChatMemberStatus.OWNER,
    ):
        return await message.reply_text(
            "Only admins can change welcome settings."
        )

    state = message.command[1].lower()

    # A is True when welcome is currently DISABLED
    A = await wlcm.find_one(chat_id)

    if state == "off":

        if A:
            return await message.reply_text(
                "Welcome messages already disabled."
            )

        await wlcm.add_wlcm(chat_id)

        await message.reply_text(
            f"Welcome messages disabled in {message.chat.title}"
        )

    elif state == "on":

        if not A:
            return await message.reply_text(
                "Welcome messages already enabled."
            )

        await wlcm.rm_wlcm(chat_id)

        await message.reply_text(
            f"Welcome messages enabled in {message.chat.title}"
        )

    else:
        await message.reply_text(usage)


# ---------------------------------------------------------

# joins currently being processed / recently greeted -> no duplicate welcomes
_welcome_inflight = set()
_welcome_recent = {}
_DUPLICATE_WINDOW = 15  # seconds


def _already_greeted(key):
    now = time.time()

    # drop old entries
    for k in [k for k, t in _welcome_recent.items() if now - t > _DUPLICATE_WINDOW]:
        _welcome_recent.pop(k, None)

    if key in _welcome_inflight or key in _welcome_recent:
        return True

    _welcome_inflight.add(key)
    return False


@app.on_chat_member_updated(filters.group, group=-3)
async def greet_new_member(_, member: ChatMemberUpdated):

    chat_id = member.chat.id

    # welcome disabled in this chat
    if await wlcm.find_one(chat_id):
        return

    if not member.new_chat_member:
        return

    # only greet real joins (not leaves, bans, promotions, etc.)
    if member.new_chat_member.status != ChatMemberStatus.MEMBER:
        return

    if (
        member.old_chat_member
        and member.old_chat_member.status == ChatMemberStatus.MEMBER
    ):
        return

    user = member.new_chat_member.user

    if not user:
        return

    guard_key = (chat_id, user.id)
    if _already_greeted(guard_key):
        return

    downloaded_pic = None
    welcomeimg = None

    try:
        count = await app.get_chat_members_count(chat_id)

        # profile photo
        try:
            if user.photo:
                downloaded_pic = await app.download_media(user.photo.big_file_id)
                pic = downloaded_pic
            else:
                pic = DEFAULT_PIC
        except Exception:
            pic = DEFAULT_PIC

        # delete previous welcome message of this chat
        old = temp.MELCOW.pop(f"welcome-{chat_id}", None)
        if old:
            try:
                await app.delete_messages(chat_id, old)
            except Exception:
                pass

        username = f"@{user.username}" if user.username else "None"

        # make sure fancy-font support files exist (downloads once)
        await ensure_fonts()

        loop = asyncio.get_running_loop()
        welcomeimg = await loop.run_in_executor(
            None,
            welcomepic,
            pic,
            user.first_name or "User",
            member.chat.title,
            user.id,
            username,
        )

        buttons = build_welcome_buttons(user)

        sent_ids = None

        # ---------- ONE message: photo + rich text + table + buttons ----------
        try:
            rich_html = build_welcome_rich_html(
                user, username, count, member.chat.title, buttons
            )
            rich_id = await loop.run_in_executor(
                None,
                _send_rich_welcome_sync,
                chat_id,
                rich_html,
                welcomeimg,
            )
            sent_ids = [rich_id]

        except RichSendUncertain as e:
            # the message may already be in the chat -> never send a second one
            LOGGER.error(f"Rich welcome status unknown, no fallback sent: {e}")

        except Exception as e:
            LOGGER.warning(
                f"Rich welcome failed, using photo + caption fallback: {e}"
            )

            # ---------- fallback: still ONE message ----------
            reply_markup = build_fallback_markup(buttons)

            sent = await app.send_photo(
                chat_id,
                photo=welcomeimg,
                caption=f"""
<blockquote>**{TOP_DECOR}**

**{member.chat.title}**

**⊰●⊱┈─★ Welcome ★─┈⊰●⊱**</blockquote>

<blockquote>**➽────────────────❥**

**_<4970032714938843839>🔻 Nᴀᴍᴇ**    ➥ {user.mention}
**_<4967853603151676186>🔻 Iᴅ**       ➥ {user.id}
**_<4967667085606912536>🔻 Usᴇʀɴᴀᴍᴇ** ➥ {username}
**_<5032776298733240935>🔻 Mᴇᴍʙᴇʀ**   ➥ {count}

**➽────────────────❥**</blockquote>

<blockquote>**{BOTTOM_DECOR}**</blockquote>
""",
                reply_markup=reply_markup,
            )
            sent_ids = [sent.id]

        if sent_ids:
            temp.MELCOW[f"welcome-{chat_id}"] = sent_ids

            # auto-delete the welcome message after 1 hour
            asyncio.create_task(delete_after(chat_id, sent_ids))

    except Exception as e:
        LOGGER.error(e, exc_info=True)

    finally:
        _welcome_inflight.discard(guard_key)
        _welcome_recent[guard_key] = time.time()

        # clean up generated and downloaded images
        safe_remove(welcomeimg)
        safe_remove(downloaded_pic)


# ---------------------------------------------------------
__menu__ = "CMD_MANAGE"
__mod_name__ = "H_B_1"
__help__ = """
_<5940628172021175671>^<🔻> /welcome on ➠ ᴇɴᴀʙʟᴇ ᴡᴇʟᴄᴏᴍᴇ ᴍᴇssᴀɢᴇs ɪɴ ᴛʜᴇ ɢʀᴏᴜᴘ.
_<5940628172021175671>^<🔻> /welcome off ➠ ᴅɪsᴀʙʟᴇ ᴡᴇʟᴄᴏᴍᴇ ᴍᴇssᴀɢᴇs ɪɴ ᴛʜᴇ ɢʀᴏᴜᴘ.
"""
