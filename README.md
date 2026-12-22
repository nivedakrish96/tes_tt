━━━━━━━━━━━━━━━━━━



<h2 align="center">
     [˹𝐒ʜᴧƨнᴧ ༭ 𝐃꧊ꝛʋɢ𝗌˼𓆩𔘓⃭𓆪]

★ [@𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ𝐒𝚀ᴜᴧᴅ](https://telegram.me/ShashaSquad) | [@𝐒ⱶ꧊ᴧƨⱶ꧊ᴧ𝐎ғғɪ](https://telegram.me/ShashaOffi) ★
</h2>
<img src="https://readme-typing-svg.herokuapp.com?color=FF0000&width=420&lines=♦𝙳𝙴𝙿𝙻𝙾𝚈+𝙾𝙽+𝙷𝙴𝚁𝙾𝙺𝚄♦;♨️+𝙽𝙾+𝙷𝙴𝚁𝙾𝙺𝚄+𝙱𝙰𝙽+𝙸𝚂𝚂𝚄𝙴+𝙰𝙻𝚂𝙾+𝚅𝙿𝚂+𝙳𝙴𝙿𝙻𝙾𝚈+📍+𝙿𝚁𝙴𝚂𝙴𝙽𝚃;🎭+𝙿𝙾𝚆𝙴𝚁𝙳+𝙱𝚈+HEART+BEAT+🎭">


<p align="center">
  <img src="https://files.catbox.moe/17xg2o.jpg">
</p>

**𝐎𝐟𝐟𝐢𝐜𝐢𝐚𝐥 𝐁𝐨𝐭 ➣ [˹𝐒ʜᴧƨнᴧ ༭ 𝐃꧊ꝛʋɢ𝗌˼𓆩𔘓⃭𓆪](https://t.me/LubMeBot)**



<img src="https://readme-typing-svg.herokuapp.com?color=FF0000&width=420&lines=⚠️𝗙𝗢𝗥𝗞+𝗧𝗛𝗜𝗦+𝗥𝗘𝗣𝗢+𝗙𝗜𝗥𝗦𝗧𝗟𝗬⚠️">


<h3 align="center">
    ─「 ᴀʙᴏᴜᴛ 」─
</h3>

A Telegram **group-management and AI chatbot** bot built with Python and Pyrogram.
It runs on a **single Telegram bot account** (bot token only) - there is no userbot,
no assistant account and no String Session to generate.

**What it does**

- AI chatbot / auto-reply with a learning knowledge base (`/chat`, `/chatbot`, `/chatreset`, `/chatstats`, block-list tools)
- `/start` panel (with optional start animation), `/help` menu and inline settings (`/settings`)
- Per-chat language selection (`/lang`)
- Authorized-user list (`/auth`, `/unauth`, `/authusers`) and an admin-cache refresh (`/reload`)
- Logging of groups the bot is added to / removed from, and a "member left" card
- Owner / sudo tools: sudo management, user block and chat blacklist, maintenance mode,
  bot statistics and usage, system info (`/lscpu`), logs, `/update`, `/restart`

━━━━━━━━━━━━━━━━━━━━

<h3 align="center">
    ─「 ᴅᴇᴩʟᴏʏ ᴏɴ ʜᴇʀᴏᴋᴜ 」─
</h3>

> Replace `<your-username>/<your-repo>` with your own GitHub repository (fork or upload this project first).

<p align="center"><a href="https://dashboard.heroku.com/new?template=https://github.com/<your-username>/<your-repo>"> <img src="https://img.shields.io/badge/Deploy%20On%20Heroku-bringle?style=for-the-badge&logo=heroku" width="220" height="38.45"/></a></p>

The deploy form asks for the required variables listed below. **No String Session is needed.**

<h3 align="center">
    ─「 ᴅᴇᴩʟᴏʏ ᴏɴ ʟᴏᴄᴀʟ ʜᴏsᴛ / ᴠᴘs 」─
</h3>

- Upgrade and update the system :
`sudo apt-get update && sudo apt-get upgrade -y`
- Install Python, pip and git :
`sudo apt-get install python3 python3-pip git -y`
- Clone the repository :
`git clone https://github.com/<your-username>/<your-repo> && cd <your-repo>`
- Install requirements (Python 3.10 or newer) :
`pip3 install -U -r requirements.txt`
- Create your env file and fill in your values (see the table below) :
`cp sample.env .env && nano .env`
- Install tmux to keep the bot running after you close the terminal :
`sudo apt install tmux && tmux`
- Run the bot :
`bash start`
- To leave the tmux session : press `Ctrl+b` then `d`

You can also use the guided installer with `bash setup`, or Docker:
`docker build -t chatbot . && docker run --env-file .env chatbot`

━━━━━━━━━━━━━━━━━━━━

### Required variables

| Variable | Description |
| --- | --- |
| `API_ID`, `API_HASH` | From https://my.telegram.org/apps |
| `BOT_TOKEN` | From [@BotFather](https://t.me/BotFather) |
| `MONGO_DB_URI` | MongoDB connection string |
| `OWNER_ID` | Your numeric Telegram user id |
| `LOGGER_ID` | Id of the log group/channel (starts with `-100`); add the bot there as admin |

Everything else is optional - see [`sample.env`](sample.env). AI provider keys for the
chatbot go in `OPENAI_API_KEYS`, `CLAUDE_API_KEYS` and `GEMINI_API_KEYS` (comma separated);
providers without a key are skipped.

> **Security:** never commit your `.env` file or paste tokens into source files. All secrets are read from environment variables.

━━━━━━━━━━━━━━━━━━━━
### Contact :
<a href="https://t.me/Lub_Me_Babe"><img title="Telegram" src="https://img.shields.io/badge/Telegram-%23000000.svg?&style=for-the-badge&logo=telegram&logoColor=61DAFB"></a>
<a href="https://instagram.com/GhsottBatt"><img title="Instagram" src="https://img.shields.io/badge/instagram-%23E4405F.svg?&style=for-the-badge&logo=instagram&logoColor=white"></a>

<img src="https://user-images.githubusercontent.com/73097560/115834477-dbab4500-a447-11eb-908a-139a6edaec5c.gif">
<img src="https://user-images.githubusercontent.com/73097560/115834477-dbab4500-a447-11eb-908a-139a6edaec5c.gif">
