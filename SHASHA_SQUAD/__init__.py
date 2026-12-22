from SHASHA_SQUAD.core.bot import SHASHA
from SHASHA_SQUAD.core.dir import dirr
from SHASHA_SQUAD.core.git import git
from SHASHA_SQUAD.misc import heroku
from .logging import LOGGER

dirr()
git()
heroku()

# The one and only Telegram client: the BOT account (bot token login).
app = SHASHA()
