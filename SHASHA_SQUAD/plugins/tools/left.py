
import asyncio
import os
import random
from typing import Union, Optional

from PIL import Image, ImageDraw, ImageFont
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from pyrogram.types import (
    ChatMemberUpdated,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from SHASHA_SQUAD import app


# Left notice auto-delete delay (seconds)
LEFT_DELETE_AFTER = 3600  # 1 hour

random_photo = [
    "https://files.catbox.moe/7f0gkr.png",
    "https://files.catbox.moe/7f0gkr.png",
]

bg_path = "SHASHA_SQUAD/assets/userinfo.png"
font_path = "SHASHA_SQUAD/assets/hiroko.ttf"

get_font = lambda font_size, font_path: ImageFont.truetype(font_path, font_size)


# ---------------------------------------------------------


async def delete_after(message, delay: int = LEFT_DELETE_AFTER):
    """Delete the given message after the specified delay."""
    try:
        await asyncio.sleep(delay)
        await message.delete()
    except Exception:
        pass


def safe_remove(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


# ---------------------------------------------------------


async def get_userinfo_img(
    bg_path: str,
    font_path: str,
    user_id: Union[int, str],
    profile_path: Optional[str] = None,
):
    bg = Image.open(bg_path)

    if profile_path:
        img = Image.open(profile_path)
        mask = Image.new("L", img.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.pieslice([(0, 0), img.size], 0, 360, fill=255)

        circular_img = Image.new("RGBA", img.size, (0, 0, 0, 0))
        circular_img.paste(img, (0, 0), mask)
        resized = circular_img.resize((400, 400))
        bg.paste(resized, (440, 160), resized)

    img_draw = ImageDraw.Draw(bg)

    img_draw.text(
        (529, 627),
        text=str(user_id).upper(),
        font=get_font(46, font_path),
        fill=(255, 255, 255),
    )

    path = f"./userinfo_img_{user_id}.png"
    bg.save(path)
    return path


# ---------------------------------------------------------


@app.on_chat_member_updated(filters.group, group=-22)
async def member_has_left(client, member: ChatMemberUpdated):

    # Only react when a member actually left
    if member.new_chat_member or not member.old_chat_member:
        return

    if member.old_chat_member.status in (
        ChatMemberStatus.BANNED,
        ChatMemberStatus.LEFT,
        ChatMemberStatus.RESTRICTED,
    ):
        return

    user = member.old_chat_member.user

    photo = None
    generated = None

    try:
        if user.photo:
            photo = await app.download_media(user.photo.big_file_id)
            generated = await get_userinfo_img(
                bg_path=bg_path,
                font_path=font_path,
                user_id=user.id,
                profile_path=photo,
            )
            welcome_photo = generated
        else:
            welcome_photo = random.choice(random_photo)

    except Exception:
        welcome_photo = random.choice(random_photo)

    caption = (
        f"**❅─────✧❅✦❅✧─────❅**\n\n"
        f"**๏ ᴀ ᴍᴇᴍʙᴇʀ ʟᴇғᴛ ᴛʜᴇ ɢʀᴏᴜᴘ🥀**\n\n"
        f"**➻** {user.mention}\n\n"
        f"**๏ ᴏᴋ ʙʏᴇ ᴅᴇᴀʀ ᴀɴᴅ ʜᴏᴘᴇ ᴛᴏ sᴇᴇ ʏᴏᴜ ᴀɢᴀɪɴ ɪɴ ᴛʜɪs ᴄᴜᴛᴇ ɢʀᴏᴜᴘ ᴡɪᴛʜ ʏᴏᴜʀ ғʀɪᴇɴᴅs✨**\n\n"
        f"**ㅤ•─╼⃝𖠁 ʙʏᴇ ♡︎ ʙᴀʙʏ 𖠁⃝╾─•**"
    )

    button_text = "๏ ᴠɪᴇᴡ ᴜsᴇʀ ๏"
    deep_link = f"tg://openmessage?user_id={user.id}"

    try:
        message = await client.send_photo(
            chat_id=member.chat.id,
            photo=welcome_photo,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton(button_text, url=deep_link)]]
            ),
        )

        # Auto-delete the left notice after 1 hour
        asyncio.create_task(delete_after(message))

    except RPCError:
        pass

    finally:
        # Clean up downloaded profile photo and generated image
        safe_remove(photo)
        safe_remove(generated)
