
import os
from urllib.parse import quote


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")

    DATABASE_URL = os.getenv("DATABASE_URL")

    if not DATABASE_URL:
        db_user = os.getenv("POSTGRES_USER")
        db_password = os.getenv("POSTGRES_PASSWORD")
        db_name = os.getenv("POSTGRES_DB")

        if db_user and db_password and db_name:
            DATABASE_URL = (
                f"postgresql+psycopg://{quote(db_user, safe='')}:"
                f"{quote(db_password, safe='')}@db:5432/"
                f"{quote(db_name, safe='')}"
            )

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    @classmethod
    def validate(cls):
        missing = []

        if not cls.SECRET_KEY:
            missing.append("SECRET_KEY")

        if not cls.SQLALCHEMY_DATABASE_URI:
            missing.append("DATABASE_URL or PostgreSQL variables")

        if missing:
            raise RuntimeError(
                f"Missing required environment variables: {', '.join(missing)}"
            )
