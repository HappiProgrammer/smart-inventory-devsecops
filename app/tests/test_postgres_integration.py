from src import db
from sqlalchemy import text


def test_postgres_database_database_connection(pg_app):
    with pg_app.app_context():
        result = db.session.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert result == "smart_inventory_test"