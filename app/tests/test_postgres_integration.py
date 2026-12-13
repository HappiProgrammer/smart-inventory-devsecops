
from sqlalchemy import text

from src import db


def valid_product():
    return {
        "name": "Laptop",
        "sku": "PG-LAP-001",
        "description": "PostgreSQL integration test laptop",
        "price": "1250.00",
        "quantity": 10,
    }


def test_postgres_database_connection(pg_app):
    with pg_app.app_context():
        result = db.session.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert result == "smart_inventory_test"


def test_postgres_create_and_get_product(pg_client):
    created = pg_client.post(
        "/api/products",
        json=valid_product(),
    )

    assert created.status_code == 201

    product = created.get_json()
    assert product["sku"] == "PG-LAP-001"

    retrieved = pg_client.get(f"/api/products/{product['id']}")

    assert retrieved.status_code == 200
    assert retrieved.get_json()["name"] == "Laptop"


def test_postgres_list_products(pg_client):
    pg_client.post("/api/products", json=valid_product())

    response = pg_client.get("/api/products")

    assert response.status_code == 200
    assert len(response.get_json()) == 1
    assert response.get_json()[0]["sku"] == "PG-LAP-001"


def test_postgres_duplicate_sku_returns_conflict(pg_client):
    first = pg_client.post(
        "/api/products",
        json=valid_product(),
    )

    second = pg_client.post(
        "/api/products",
        json=valid_product(),
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_postgres_update_and_delete_product(pg_client):
    created = pg_client.post(
        "/api/products",
        json=valid_product(),
    )

    product_id = created.get_json()["id"]

    updated_data = valid_product()
    updated_data["name"] = "Updated PostgreSQL Laptop"
    updated_data["sku"] = "PG-LAP-002"

    updated = pg_client.put(
        f"/api/products/{product_id}",
        json=updated_data,
    )

    assert updated.status_code == 200
    assert updated.get_json()["name"] == "Updated PostgreSQL Laptop"

    deleted = pg_client.delete(f"/api/products/{product_id}")

    assert deleted.status_code == 204

    retrieved = pg_client.get(f"/api/products/{product_id}")
    assert retrieved.status_code == 404
