import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://inventory_user:inventory_password@localhost:5432/inventory",
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
