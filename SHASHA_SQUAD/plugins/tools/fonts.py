import html
import re
from string import ascii_lowercase as LOW, ascii_uppercase as UP, digits as NUM

from pyrogram import enums, filters
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from SHASHA_SQUAD import app

#print("fonts] font")

# ---------- Font styles ----------
def _table(upper=None, lower=None, nums=None):
    table = {}
    for plain, styled in ((UP, upper), (LOW, lower), (NUM, nums)):
        if styled:
            table.update(str.maketrans(plain, "".join(styled)))
    return table


def _run(start, count=26):
    return [chr(start + i) for i in range(count)]


def _math(start, nums=None, holes=None):
    """Unicode math alphabet. Some letters live outside the block (holes)."""
    upper, lower = _run(start), _run(start + 26)
    for plain, styled in (holes or {}).items():
        target, base = (upper, UP) if plain in UP else (lower, LOW)
        target[base.index(plain)] = styled
    return _table(upper, lower, _run(nums, 10) if nums else None)


def _map(table):
    return staticmethod(lambda text: text.translate(table))


def _marks(marks):
    """Add combining marks after every visible character."""
    return staticmethod(
        lambda text: "".join(c if c.isspace() else c + marks for c in text)
    )


def _wrap(left, right):
    """Decorate every word."""
    return staticmethod(
        lambda text: "\n".join(
            " ".join(f"{left}{w}{right}" for w in line.split())
            for line in text.split("\n")
        )
    )


def _join(separator):
    return staticmethod(
        lambda text: "\n".join(separator.join(line) for line in text.split("\n"))
    )


def _both(chars):
    """One alphabet used for capital and small letters."""
    return _map(_table(chars, chars))


_SCRIPT_HOLES = dict(zip("BEFHILMRego", "ℬℰℱℋℐℒℳℛℯℊℴ"))
_FRAKTUR_HOLES = dict(zip("CHIRZ", "ℭℌℑℜℨ"))
_DOUBLE_HOLES = dict(zip("CHNPQRZ", "ℂℍℕℙℚℝℤ"))

_SMALL = "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"
_CIRCLE_NUMS = "⓪①②③④⑤⑥⑦⑧⑨"
_FLIP_PLAIN = LOW + UP + NUM + ".,!?'\"()[]{}<>_&"
_FLIP = (
    "ɐqɔpǝɟƃɥᴉɾʞlɯuodbɹsʇnʌʍxʎz"
    "∀ꓭƆꓷƎℲ⅁HIſꓘ˥WNOԀῸꓤS⊥∩ΛMX⅄Z"
    "0ƖᘔƐㄣϛ9ㄥ86"
    "˙'¡¿,„)(][}{><‾⅋"
)
_FLIP_TABLE = str.maketrans(_FLIP_PLAIN, _FLIP)
_MIRROR_TABLE = str.maketrans(
    LOW + UP + "()[]{}<>",
    "ɒdɔbɘʇǫʜiꞁʞlmnoqpɿƨƚuvwxyz" "AᙠƆᗡƎꟻӘHIႱꓘ⅃MИOꟼỌЯƧTUVWXYZ" ")(][}{><",
)


class Fonts:
    # Page 1
    typewriter = _map(_math(0x1D670, nums=0x1D7F6))
    outline = _map(_math(0x1D538, nums=0x1D7D8, holes=_DOUBLE_HOLES))
    serif = _map(_math(0x1D400, nums=0x1D7CE))
    bold_cool = _map(_math(0x1D468))
    cool = _map(_math(0x1D434, holes={"h": "ℎ"}))
    smallcap = _both(_SMALL)
    script = _map(_math(0x1D49C, holes=_SCRIPT_HOLES))
    script_bolt = _map(_math(0x1D4D0))
    tiny = _map(_table("ᴬᴮᶜᴰᴱᶠᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᵠᴿˢᵀᵁⱽᵂˣʸᶻ", "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖᵠʳˢᵗᵘᵛʷˣʸᶻ", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
    comic = _both("ᗩᗷᑕᗪEᖴGᕼIᒍKᒪᗰᑎOᑭᑫᖇᔕTᑌᐯᗯ᙭Yᘔ")
    sans = _map(_math(0x1D5D4, nums=0x1D7EC))
    slant_sans = _map(_math(0x1D63C))
    slant = _map(_math(0x1D608))
    sim = _map(_math(0x1D5A0, nums=0x1D7E2))
    circles = _map(_table(_run(0x24B6), _run(0x24D0), _CIRCLE_NUMS))
    circle_dark = _map(_table(_run(0x1F150), _run(0x1F150), "⓿❶❷❸❹❺❻❼❽❾"))
    gothic = _map(_math(0x1D504, holes=_FRAKTUR_HOLES))
    gothic_bolt = _map(_math(0x1D56C))
    cloud = _marks("\u035c\u0361")
    happy = _marks("\u0306\u0308")
    sad = _marks("\u0311\u0308")

    # Page 2
    special = staticmethod(
        lambda text: "".join(
            chr(0x1F1E6 + LOW.index(c.lower())) + " " if c in LOW + UP else c
            for c in text
        )
    )
    squares = _map(_table(_run(0x1F130), _run(0x1F130)))
    squares_bold = _map(_table(_run(0x1F170), _run(0x1F170)))
    andalucia = _both("ꪖ᥇ᥴᦔꫀᠻᧁꫝ𝓲𝓳𝘬ꪶꪑꪀꪮρ𝘲𝘳𝘴𝓽ꪊꪜ᭙᥊ꪗɀ")
    manga = _both("卂乃匚ᗪ乇千Ꮆ卄丨ﾌҜㄥ爪几ㄖ卩Ɋ尺丂ㄒㄩᐯ山乂ㄚ乙")
    stinky = _marks("\u033e")
    bubbles = _marks("\u0325\u0366")
    underline = _marks("\u035f")
    ladybug = _both("ꍏꌃꉓꀸꍟꎇꁅꃅꀤꀭꀘ꒒ꎭꈤꂦᖘꆰꋪꌗ꓄ꀎᐯꅏꊼꌩꁴ")
    rays = _marks("\u0489")
    birds = _marks("\u0488")
    slash = _marks("\u0338")
    stop = _marks("\u20e0")
    skyline = _marks("\u033a\u0346")
    arrows = _marks("\u034e")
    qvnes = _both("ልጌርዕቿቻኗዘጎጋጕረጠክዐየዒዪነፕሁሀሠሸሃጊ")
    strike = _marks("\u0336")
    frozen = _marks("\u0f19")

    # Page 3
    wide = _map({**_table(_run(0xFF21), _run(0xFF41), _run(0xFF10, 10)), 32: "\u3000"})
    flip = staticmethod(lambda text: text.translate(_FLIP_TABLE)[::-1])
    mirror = staticmethod(lambda text: text.translate(_MIRROR_TABLE)[::-1])
    currency = _both("₳฿₵ĐɆ₣₲ⱧłJ₭Ⱡ₥₦Ø₱QⱤ₴₮ɄV₩ӾɎⱫ")
    greek = _both("αв¢∂єƒgнιנкℓмησρqяѕтυνωχуz")
    magic = _both("ค๒ς๔єŦɠђเןкɭ๓ภ๏קợгรtยשฬאץչ")
    paren = _map(_table(_run(0x249C), _run(0x249C), "0⑴⑵⑶⑷⑸⑹⑺⑻⑼"))
    spaced = _join(" ")
    hearts = _join("♥")
    stars = _wrap("★彡 ", " 彡★")
    sparkle = _wrap("✧･ﾟ", "ﾟ･✧")
    crown = _wrap("♛", "♛")
    flower = _wrap("✿", "✿")
    brackets = _wrap("【", "】")
    corners = _wrap("『", "』")
    wings = _wrap("꧁", "꧂")
    wavy = _marks("\u0330")
    double_line = _marks("\u0333")


# ---------- Plugin ----------
USAGE_TEXT = (
    "❍ Please provide some text to stylize, or reply to a message.\n\n"
    "Example:\n`/fonts Hello world!`\n"
    "Or reply to any text message with `/font`"
)

COMMAND_REGEX = re.compile(r"^/fonts?(?:@\w+)?(?:\s+|$)", re.IGNORECASE)


def extract_text(message):
    """Text or caption of a message, without a leading /font or /fonts."""
    if not message:
        return ""
    raw = message.text or message.caption or ""
    return COMMAND_REGEX.sub("", str(raw), count=1).strip()


def first_page():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("𝚃𝚢𝚙𝚎𝚠𝚛𝚒𝚝𝚎𝚛", callback_data="style+typewriter"),
            InlineKeyboardButton("𝕆𝕦𝕥𝕝𝕚𝕟𝕖", callback_data="style+outline"),
            InlineKeyboardButton("𝐒𝐞𝐫𝐢𝐟", callback_data="style+serif"),
        ],
        [
            InlineKeyboardButton("𝑺𝒆𝒓𝒊𝒇", callback_data="style+bold_cool"),
            InlineKeyboardButton("𝑆𝑒𝑟𝑖𝑓", callback_data="style+cool"),
            # Fixed callback: "smallcap" (matches method name)
            InlineKeyboardButton("Sᴍᴀʟʟ Cᴀᴘs", callback_data="style+smallcap"),
        ],
        [
            InlineKeyboardButton("𝓈𝒸𝓇𝒾𝓅𝓉", callback_data="style+script"),
            InlineKeyboardButton("𝓼𝓬𝓻𝓲𝓹𝓽", callback_data="style+script_bolt"),
            InlineKeyboardButton("ᵗⁱⁿʸ", callback_data="style+tiny"),
        ],
        [
            InlineKeyboardButton("ᑕOᗰIᑕ", callback_data="style+comic"),
            InlineKeyboardButton("𝗦𝗮𝗻𝘀", callback_data="style+sans"),
            InlineKeyboardButton("𝙎𝙖𝙣𝙨", callback_data="style+slant_sans"),
        ],
        [
            InlineKeyboardButton("𝘚𝘢𝘯𝘴", callback_data="style+slant"),
            InlineKeyboardButton("𝖲𝖺𝗇𝗌", callback_data="style+sim"),
            InlineKeyboardButton("Ⓒ︎Ⓘ︎Ⓡ︎Ⓒ︎Ⓛ︎Ⓔ︎Ⓢ︎", callback_data="style+circles"),
        ],
        [
            InlineKeyboardButton("🅒︎🅘︎🅡︎🅒︎🅛︎🅔︎🅢︎", callback_data="style+circle_dark"),
            InlineKeyboardButton("𝔊𝔬𝔱𝔥𝔦𝔠", callback_data="style+gothic"),
            InlineKeyboardButton("𝕲𝖔𝖙𝖍𝖎𝖈", callback_data="style+gothic_bolt"),
        ],
        [
            InlineKeyboardButton("C͜͡l͜͡o͜͡u͜͡d͜͡s͜͡", callback_data="style+cloud"),
            InlineKeyboardButton("H̆̈ă̈p̆̈p̆̈y̆̈", callback_data="style+happy"),
            InlineKeyboardButton("S̑̈ȃ̈d̑̈", callback_data="style+sad"),
        ],
        [
            InlineKeyboardButton("ᴄʟᴏsᴇ", callback_data="close_reply"),
            InlineKeyboardButton("ɴᴇxᴛ ➻", callback_data="nxt"),
        ],
    ])


def second_page():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🇸 🇵 🇪 🇨 🇮 🇦 🇱 ", callback_data="style+special"),
            InlineKeyboardButton("🅂🅀🅄🄰🅁🄴🅂", callback_data="style+squares"),
            InlineKeyboardButton("🆂︎🆀︎🆄︎🅰︎🆁︎🅴︎🆂︎", callback_data="style+squares_bold"),
        ],
        [
            InlineKeyboardButton("ꪖꪀᦔꪖꪶꪊᥴ𝓲ꪖ", callback_data="style+andalucia"),
            InlineKeyboardButton("爪卂几ᘜ卂", callback_data="style+manga"),
            InlineKeyboardButton("S̾t̾i̾n̾k̾y̾", callback_data="style+stinky"),
        ],
        [
            InlineKeyboardButton("B̥ͦu̥ͦb̥ͦb̥ͦl̥ͦe̥ͦs̥ͦ", callback_data="style+bubbles"),
            InlineKeyboardButton("U͟n͟d͟e͟r͟l͟i͟n͟e͟", callback_data="style+underline"),
            InlineKeyboardButton("꒒ꍏꀷꌩꌃꀎꁅ", callback_data="style+ladybug"),
        ],
        [
            InlineKeyboardButton("R҉a҉y҉s҉", callback_data="style+rays"),
            InlineKeyboardButton("B҈i҈r҈d҈s҈", callback_data="style+birds"),
            InlineKeyboardButton("S̸l̸a̸s̸h̸", callback_data="style+slash"),
        ],
        [
            InlineKeyboardButton("s⃠t⃠o⃠p⃠", callback_data="style+stop"),
            InlineKeyboardButton("S̺͆k̺͆y̺͆l̺͆i̺͆n̺͆e̺͆", callback_data="style+skyline"),
            InlineKeyboardButton("A͎r͎r͎o͎w͎s͎", callback_data="style+arrows"),
        ],
        [
            InlineKeyboardButton("ዪሀክቿነ", callback_data="style+qvnes"),
            InlineKeyboardButton("S̶t̶r̶i̶k̶e̶", callback_data="style+strike"),
            InlineKeyboardButton("F༙r༙o༙z༙e༙n༙", callback_data="style+frozen"),
        ],
        [
            InlineKeyboardButton("ᴄʟᴏsᴇ", callback_data="close_reply"),
            InlineKeyboardButton("ʙᴀᴄᴋ", callback_data="nxt+0"),
            InlineKeyboardButton("ɴᴇxᴛ ➻", callback_data="nxt+2"),
        ],
    ])


def third_page():
    styles = [
        ("wide", "Wide"), ("flip", "Flip"), ("mirror", "Mirror"),
        ("currency", "Money"), ("greek", "Greek"), ("magic", "Magic"),
        ("paren", "Paren"), ("spaced", "Spaced"), ("hearts", "Love"),
        ("stars", "Stars"), ("sparkle", "Spark"), ("crown", "Crown"),
        ("flower", "Flower"), ("brackets", "Box"), ("corners", "Japan"),
        ("wings", "Wings"), ("wavy", "Wavy"), ("double_line", "Double"),
    ]
    buttons = [
        InlineKeyboardButton(getattr(Fonts, name)(label), callback_data=f"style+{name}")
        for name, label in styles
    ]
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    rows.append([
        InlineKeyboardButton("ᴄʟᴏsᴇ", callback_data="close_reply"),
        InlineKeyboardButton("ʙᴀᴄᴋ", callback_data="nxt"),
    ])
    return InlineKeyboardMarkup(rows)


@app.on_message(filters.command(["font", "fonts"]))
async def style_buttons(c, m):
    # Typed text wins; otherwise use the replied message
    text = extract_text(m)
    target = m
    if not text:
        target = m.reply_to_message
        text = extract_text(target)

    if not text:
        return await m.reply_text(USAGE_TEXT)

    # The preview replies to the message holding the text,
    # so the style buttons can read it back later
    await target.reply_text(
        f"<code>{html.escape(text)}</code>",
        parse_mode=enums.ParseMode.HTML,
        reply_markup=first_page(),
    )


@app.on_callback_query(filters.regex(r"^nxt"))
async def nxt(c, m):
    await m.answer()
    pages = {"nxt": second_page, "nxt+2": third_page}
    markup = pages.get(m.data, first_page)()
    try:
        await m.message.edit_reply_markup(markup)
    except MessageNotModified:
        pass


@app.on_callback_query(filters.regex(r"^style\+"))
async def style(c, m):
    _, style_name = m.data.split("+", 1)

    # Get font function safely
    cls = getattr(Fonts, style_name, None)
    if not cls:
        return await m.answer("⚠️ Unknown font style selected!", show_alert=True)

    source = m.message.reply_to_message
    if not source and m.message.reply_to_message_id:
        source = await c.get_messages(m.message.chat.id, m.message.reply_to_message_id)

    text = extract_text(source)
    if not text:
        return await m.answer(
            "❍ Original message not found. Send /font again.", show_alert=True
        )

    new_text = cls(text)
    if len(new_text) > 4096:
        return await m.answer(
            "❍ Text is too long for this style. Try a shorter one.", show_alert=True
        )

    await m.answer()
    try:
        # Parsing is disabled so characters like ** __ ` < > stay as typed
        await m.message.edit_text(
            new_text,
            parse_mode=enums.ParseMode.DISABLED,
            reply_markup=m.message.reply_markup,
        )
    except MessageNotModified:
        pass

__menu__ = "CMD_MANAGE"
__mod_name__ = "H_B_17"
__help__ = """
_<5940628172021175671>^<🔻> /fonts <text> ➠ ᴄᴏɴᴠᴇʀᴛꜱ ɴᴏʀᴍᴀʟ ᴛᴇxᴛ ɪɴᴛᴏ ᴍᴜʟᴛɪᴘʟᴇ ʙᴇᴀᴜᴛɪꜰᴜʟ ꜱᴛʏʟɪꜱʜ ꜰᴏɴᴛꜱ.
"""
