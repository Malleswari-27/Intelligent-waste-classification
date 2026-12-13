"""MongoDB connection management and collection helpers."""

import logging
from typing import Optional

from pymongo import DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .config import get_settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    def __init__(self) -> None:
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.connected: bool = False
        self.last_error: Optional[str] = None

    def connect(self) -> None:
        settings = get_settings()
        try:
            self.client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=3000)
            self.client.admin.command("ping")
            self.db = self.client[settings.mongodb_db_name]
            collection = self.db[settings.mongodb_collection]
            collection.create_index([("created_at", DESCENDING)])
            collection.create_index([("category", 1)])
            collection.create_index([("recyclable", 1)])
            self.connected = True
            self.last_error = None
            logger.info("Connected to MongoDB database '%s'.", settings.mongodb_db_name)
        except PyMongoError as exc:
            self.connected = False
            self.last_error = str(exc)
            logger.warning("MongoDB connection failed at startup: %s", exc)

    def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None
            self.connected = False

    def get_collection(self) -> Optional[Collection]:
        if not self.connected or self.db is None:
            self.connect()
        if not self.connected or self.db is None:
            return None
        settings = get_settings()
        return self.db[settings.mongodb_collection]


db_manager = DatabaseManager()
