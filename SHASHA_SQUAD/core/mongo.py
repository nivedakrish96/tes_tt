from motor.motor_asyncio import AsyncIOMotorClient as _mongo_client_
from pymongo import MongoClient

import config

from ..logging import LOGGER

if not config.MONGO_DB_URI:
    LOGGER(__name__).error(
        "MONGO_DB_URI is not set. Add your MongoDB connection string to the "
        "environment (.env) and restart the bot."
    )
    raise SystemExit(1)

_mongo_async_ = _mongo_client_(config.MONGO_DB_URI)
_mongo_sync_ = MongoClient(config.MONGO_DB_URI)
mongodb = _mongo_async_.SHASHA_SQUAD
pymongodb = _mongo_sync_.SHASHA_SQUAD
