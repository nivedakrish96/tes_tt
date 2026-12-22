import re
import os
from os import getenv
from dotenv import load_dotenv
from pyrogram import filters

load_dotenv()

# Get this value from my.telegram.org/apps
API_ID = int(getenv("API_ID","36329946"))
API_HASH = getenv("API_HASH", "c78d91c70a534c080e12b4e38a3087e9")
# ------------------------------------------------------
BOT_TOKEN = getenv("BOT_TOKEN", "9261463410:AAGmVeZYCdvn5scU_Gpj3DnzeqLxiIM73Hw")
# -------------------------------------------------------
# Get this value from  on Telegram by /id
OWNER_ID = int(getenv("OWNER_ID", 8701871248))
SUDOERS = getenv("SUDOERS", "1281282633 8671058334 6773435708 ").split()
OWNER_USERNAME = getenv("OWNER_USERNAME","KoigRja144")
DEV_USERNAME = getenv("DEV_USERNAME","Lub_Me_babe")
ADMINS_ID_STR = getenv("ADMINS_ID", "8701871248 1281282633 6773435708 8671058334").split()
ADMINS_ID = [int(admin_id) for admin_id in ADMINS_ID_STR if admin_id.isdigit()]
# --------------------------------------------------------
BOT_USERNAME = getenv("BOT_USERNAME" , "LubMeBot")
# --------------------------------------------------------
BOT_NAME = getenv("BOT_NAME" , "ࣰ𑫏ⳢⅬᤌໍᤌ᭄ᰈⅬᤌໍᤌ𑂞ⳣവ๓ํ ˼𓆩𔘓⃭𓆪")
# ---------------------------------------------------------

EVALOP = list(map(int, getenv("EVALOP", "1281282633 8671058334 6773435708").split()))
MONGO_DB_URI = getenv("MONGO_DB_URI","mongodb+srv://zewdatabase:ijoXgdmQ0NCyg9DO@zewgame.urb3i.mongodb.net/ontap?retryWrites=true&w=majority")
GPT_API = getenv("GPT_API", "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")
PLAYHT_API = getenv("PLAYHT_API", "22e323f342024c0fb4ee430eeb9d0011")
DATABASE_NAME = getenv("DATABASE_NAME","aisanaFed")
#ChatBot
MONGO_URL = getenv("MONGO_URL","mongodb+srv://iamnobita1:nobitamusic1@cluster0.k08op.mongodb.net/?retryWrites=true&w=majority")
#Reaction Bot - TRUE on / FALSE off
REACTION_ENABLED = getenv("REACTION_ENABLED","True")

DURATION_LIMIT_MIN = int(getenv("DURATION_LIMIT", 17000))

# Chat id of a group for logging bot's activities
LOGGER_ID = int(getenv("LOGGER_ID", "-1002275616383"))
LOG_GROUP_ID = int(getenv("LOG_GROUP_ID", "-1002275616383"))
LOG_CHANNEL = int(getenv("LOG_CHANNEL", "-1002275616383")) #fed_logs


SUPPORT_CHANNEL = getenv("SUPPORT_CHANNEL", "https://t.me/ShashaOffi")
SUPPORT_CHAT = getenv("SUPPORT_CHAT", "https://t.me/TamilLovE1246")
MUST_JOIN = getenv("MUST_JOIN", "ShashaSquad")

#Ranking
AUTOPOST_TIME_HOUR = 21
AUTOPOST_TIME_MINUTE = 0

#Auto Gcast/Broadcast Handler (True = broadcast on , False = broadcast off During Hosting, Dont Do anything here.)
AUTO_GCAST = os.getenv("AUTO_GCAST","False")
#Auto Broadcast Message That You Want Use In Auto Broadcast In All Groups.
AUTO_GCAST_MSG = getenv("AUTO_GCAST_MSG", "<blockquote>⋆｡°✩ **𝐋ᴇᴛƨ𝐕ɪʙᴇ𝐎ᴜᴛ** ✩°｡⋆\n[💋⟵꯭᪵〬𓂋⃝᜴͓ ⃪𝐒ㅤ͓ᷘɪㅤ⃪ᷢ𝐋ㅤ͓ᷴᴜㅤ⃪͓ᷚ𝐊 ₋ ͓ᷤᴋㅤ͢ ̌̍𝐔 🍷𓂃](https://t.me/SilukkuMusicBot)</blockquote>\n<blockquote>➽───𝐅ᴇᴧᴛᴜꝛᴇ𝗌-ɪɴ𝗌ɪᴅᴇ───❥\n🔻 ꝛᴏ𝗌ᴇ ғᴜηᴄᴛɪᴏɴ𝗌|ғᴇᴅ ❅ ꝛᴧηᴋɪɴɢ\n🔻 ᴡʜɪ𝗌ᴘᴇꝛ ϻ𝗌ɢ ❅ 𝗌ᴧηɢ-ϻᴧᴛᴧ\n🔻 ϻᴇɴᴛɪᴏη ❅ ᴄʜᴧᴛ|ꝛᴇᴧᴄᴛ\n─⋆｡°✩ **𝐋ᴏᴠᴇ-𝐌ᴧɢɪᴄ** ✩°｡⋆─\n🔻 ᴄᴏᴜᴘʟᴇ𝗌   ❅ ʟᴏᴠᴇ\n🔻 ғʟᴧϻᴇs     ❅ ᴜꝛᴜᴛᴛᴜ\n─⋆｡°✩ **𝐓ʜᴇ-𝐁ꝛᴇᴧᴋᴅᴏᴡɴ** ✩°｡⋆─\n🔻 ʟᴧɢ-ғʀᴇᴇ ϻᴜ𝗌ɪᴄ\n🔻 ᴠɪᴅᴇᴏ/ᴧᴜᴅɪᴏ ᴅᴏᴡηʟᴏᴧᴅ\n🔻 𝗌ᴜᴘᴘᴏꝛᴛ ʟɪηᴋs/ᴜꝛʟ'𝗌\n🔻 𝗌ᴜᴘᴘᴏꝛᴛ ʟɪᴠᴇ-𝗌ᴛʀᴇᴧϻ\n🔻 𝗌ᴜᴘᴘᴏꝛᴛ ɪɴ𝗌ᴛᴧ ᴅᴏᴡηʟᴏᴧᴅ𝗌</blockquote>\n<blockquote>𝆺𝅥 𝐃σит тσʋᴄн мʏ || [𝐂𝖗𝖚𝖘𝖍 🦇](https://t.me/rajeshrakis) ||</blockquote>")



# Time after which bot will suggest random chats about bot commands.
AUTO_SUGGESTION_TIME = int(
    getenv("AUTO_SUGGESTION_TIME", "3")
)  # Remember to give value in Seconds

# Set it True if you want to bot to suggest about bot commands to random chats of your bots.
AUTO_SUGGESTION_MODE = getenv("AUTO_SUGGESTION_MODE", "True")
# Cleanmode time after which bot will delete its old messages from chats
CLEANMODE_DELETE_MINS = int(
    getenv("CLEANMODE_MINS", "5")
)  # Remember to give value in Seconds

## Fill these variables if you're deploying on heroku.
HEROKU_APP_NAME = getenv("HEROKU_APP_NAME")
# Get it from http://dashboard.heroku.com/account
HEROKU_API_KEY = getenv("HEROKU_API_KEY", "HRKU-fc1b7aea-b37a-4015-9877-8c3967ee97bc")

UPSTREAM_REPO = getenv(
    "UPSTREAM_REPO",
    "https://github.com/LubMeBabe/Sandy-Manger",
)
UPSTREAM_BRANCH = getenv("UPSTREAM_BRANCH", "master")
GIT_TOKEN = getenv(
    "GIT_TOKEN", None
)  # Fill this variable if your upstream repository is private



SHASHA_PICS = [
    "https://files.catbox.moe/7f0gkr.png",
    "https://files.catbox.moe/mus8qn.jpg",
    "https://files.catbox.moe/n7t6ma.jpg",
    "https://files.catbox.moe/tb66lq.jpg",
    "https://files.catbox.moe/imwrq4.jpg",
    "https://files.catbox.moe/3u3dcp.jpg",
    "https://files.catbox.moe/70fnlf.jpg",
    "https://files.catbox.moe/i8r1dm.jpg",
    "https://files.catbox.moe/5u11yx.jpg"
]

RANKING_PIC = "https://plain-apac-prod-public.komododecks.com/202611/12/hjQuIQzvfcTMElBiGfva/image.png"

START_IMG_URL = getenv(
    "START_IMG_URL", "https://plain-apac-prod-public.komododecks.com/202612/16/deYM722vv6RkepsYuB3s/image.jpg"
)
PING_IMG_URL = getenv(
    "PING_IMG_URL", "https://plain-apac-prod-public.komododecks.com/202611/13/3mN2uVYopMqzlwO9ic6S/image.png"
)
STATS_IMG_URL = "https://graph.org/file/f21bcb4b8b9c421409b64.png"

GREET = [
    "💞", "🥂", "🔍", "🧪", "🥂", "⚡️", "🔥", "🦋", "🎩", "🌈", "🍷", "🥂", "🦋", "🥃", "🥤", "🕊️",
    "🦋", "🦋", "🕊️", "⚡️", "🕊️", "⚡️", "⚡️", "🥂", "💌", "🥂", "🥂", "🧨"
]
MENTION_USERNAMES = [
    "/start",
    "/help",
    "Ghost Bat",
    "Shasha",
    "bat here",
    "@"
]
START_REACTIONS = [
    "👍", "👎", "❤️", "🔥", "🥰", "👏", "😁", "🤔", 
    "🤯", "😱", "🤬", "😢", "🎉", "🤩", "🤮", "💩",
    "🙏", "👌", "🕊", "🤡", "🥱", "🥴", "😍", "🐳",
    "❤", "🔥", "💔", "💯", "🤣", "⚡", "💘", "🏆",
    "🍓", "🍾", "💋", "💘", "😈", "😴", "😭", "🤓",
    "👻", "👨‍💻", "👀", "🎃", "🙈", "😇", "😨", "🤝",
    "✍", "🤗", "🫡", "🎅", "🎄", "☃", "💅", "🤪",
    "🗿", "🆒", "💘", "🙉", "🦄", "😘", "💊", "🙊",
    "😎", "👾", "🤷‍♂", "🤷", "🤷‍♀", "😡"
]


#       ___ ______________   _____ __________________________________________   ________________
#      /   |   \_   _____/  /  _  \\______   \__    ___/\______   \_   _____/  /  _  \__    ___/
#     /    ~    \    __)_  /  /_\  \|       _/ |    |    |    |  _/|    __)_  /  /_\  \|    |   
#     \    Y    /        \/    |    \    |   \ |    |    |    |   \|        \/    |    \    |   
#      \___|_  /_______  /\____|__  /____|_  / |____|    |______  /_______  /\____|__  /____|   
#            \/        \/         \/       \/                   \/        \/         \/         

BANNED_USERS = filters.user()
#BANNED_USERS = filters.user([])
adminlist = {}
lyrical = {}
votemode = {}
autoclean = []
confirmer = {}
chatstats = {}
userstats = {}
clean = {}

autoclean = []


def time_to_seconds(time):
    stringt = str(time)
    return sum(int(x) * 60**i for i, x in enumerate(reversed(stringt.split(":"))))


DURATION_LIMIT = int(time_to_seconds(f"{DURATION_LIMIT_MIN}:00"))


if SUPPORT_CHANNEL:
    if not re.match("(?:http|https)://", SUPPORT_CHANNEL):
        raise SystemExit(
            "[ERROR] - Your SUPPORT_CHANNEL url is wrong. Please ensure that it starts with https://"
        )

if SUPPORT_CHAT:
    if not re.match("(?:http|https)://", SUPPORT_CHAT):
        raise SystemExit(
            "[ERROR] - Your SUPPORT_CHAT url is wrong. Please ensure that it starts with https://"
        )
