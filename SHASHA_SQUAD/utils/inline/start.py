from pyrogram.enums import ButtonStyle
from pyrogram.types import InlineKeyboardButton
import config
from SHASHA_SQUAD import app


def start_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_1"],
                url=f"https://t.me/{app.username}?startgroup=true",
                style=ButtonStyle.SUCCESS,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_12"],
                callback_data="settings_back_helper",
                style=ButtonStyle.PRIMARY,
            ),
        ],
        [
            InlineKeyboardButton(text=_["CHT"], url=config.SUPPORT_CHAT, style=ButtonStyle.PRIMARY),
            InlineKeyboardButton(text=_["NET"], url=config.SUPPORT_CHANNEL, style=ButtonStyle.PRIMARY),
        ],
        [
            InlineKeyboardButton(
                text=_["DEV"],
                url=f"https://t.me/{config.DEV_USERNAME}",
                style=ButtonStyle.DANGER,
            ),
            InlineKeyboardButton(
                text=_["DEPLOY"],
                url=f"https://t.me/{config.BOT_USERNAME}?start=deploy_start",
                style=ButtonStyle.SUCCESS,
            ),
        ],
    ]
    return buttons


def private_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_1"],
                url=f"https://t.me/{app.username}?startgroup=true",
                style=ButtonStyle.SUCCESS,
            )
        ],
        [
            InlineKeyboardButton(text=_["CHT"], url=config.SUPPORT_CHAT, style=ButtonStyle.PRIMARY),
            InlineKeyboardButton(text=_["NET"], url=config.SUPPORT_CHANNEL, style=ButtonStyle.PRIMARY),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_4"],
                callback_data="settings_back_helper",
                style=ButtonStyle.DANGER,
            )
        ],
        [
            InlineKeyboardButton(
                text=_["DEV"],
                url=f"https://t.me/{config.DEV_USERNAME}",
                style=ButtonStyle.SUCCESS,
            ),
            InlineKeyboardButton(
                text=_["DEPLOY"],
                url=f"https://t.me/{config.BOT_USERNAME}?start=deploy_start",
                style=ButtonStyle.SUCCESS,
            ),
        ],
    ]
    return buttons
