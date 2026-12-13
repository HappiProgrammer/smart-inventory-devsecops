import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


from src import create_app, db


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-only-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

class PostgreSQLTestConfig(TestConfig):
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL")


def load_test_database_url():
    """Load TEST_DATABASE_URL without exposing credentials."""
    if os.getenv("TEST_DATABASE_URL"):
        return os.environ["TEST_DATABASE_URL"]


    env_file = Path(".env")
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line.startswith("TEST_DATABASE_URL="):
                return line.split("=", 1)[1].strip().strip("\"'")


    raise RuntimeError(
        "TEST_DATABASE_URL is required for PostgresSQL integration tests."
    )


@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()



@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def pg_app():
    database_url = load_test_database_url()
    url = make_url(database_url)

    if url.get_backend_name() != "postgresql":
        raise RuntimeError("PostgreSQL integration tests require PostgreSQL.")

    if url.database != "smart_inventory_test":
        raise RuntimeError(
            "Refusing to run integration tests against a non-test database."
        )

    engine = create_engine(database_url, pool_pre_ping=True)

    try:
        with engine.connect() as connection:
            database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database != "smart_inventory_test":
                raise RuntimeError("Unexpected PostgresSQL database.")


        PostgreSQLTestConfig.SQLALCHEMY_DATABASE_URI = database_url
        app = create_app(PostgreSQLTestConfig)

        with app.app_context():
            db.create_all()
            yield app
            db.session.remove()
            db.drop_all()
    finally: 
        engine.dispose()


@pytest.fixture
def pg_client(pg_app):
    return pg_app.test_client()