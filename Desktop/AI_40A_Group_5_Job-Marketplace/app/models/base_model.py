from abc import ABC, abstractmethod

from app.database import Database


class BaseModel(ABC):
    """Abstract base model: shared helpers that open, use and always close a connection."""

    @property
    @abstractmethod
    def table_name(self):
        ...

    @staticmethod
    def _fetch_one(query, params=None):
        db = Database()
        try:
            return db.fetch_one(query, params)
        finally:
            db.close()

    @staticmethod
    def _fetch_all(query, params=None):
        db = Database()
        try:
            return db.fetch_all(query, params)
        finally:
            db.close()

    @staticmethod
    def _execute(query, params=None):
        db = Database()
        try:
            db.execute(query, params)
        finally:
            db.close()
