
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


def create_pg_product(client, quantity=10, sku="PG-ORDER-001"):
    response = client.post(
        "/api/products",
        json={
            "name": "Order Test Laptop",
            "sku": sku,
            "description": "PostgreSQL order integration test",
            "price": "1240.00",
            "quantity": quantity,
        },
    )
    assert response.status_code == 201
    return response.get_json()


def create_pg_order(client, product_id, quantity=3):
    return client.post(
        "/api/orders",
        json={
            "customer_name": "PostgreSQL Test Customer",
            "items": [
                {
                    "product_id": product_id,
                    "quantity": quantity,
                }
            ],
        },
    )


def test_postgres_create_order_and_deduct_stock(pg_client):
    product = create_pg_product(pg_client)

    response = create_pg_order(pg_client, product["id"], quantity=3)

    assert response.status_code == 201
    assert response.get_json()["status"] == "pending"

    updated = pg_client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated["quantity"] == 7


def test_postgres_insufficient_stock_preserves_inventory(pg_client):
    product = create_pg_product(pg_client, quantity=2)

    response = create_pg_order(pg_client, product["id"], quantity=5)

    assert response.status_code == 409

    updated = pg_client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated["quantity"] == 2


def test_postgres_cancel_order_restores_stock(pg_client):
    product = create_pg_product(pg_client)

    created = create_pg_order(pg_client, product["id"], quantity=4)
    assert created.status_code == 201

    order_id = created.get_json()["id"]

    cancelled = pg_client.post(
        f"/api/orders/{order_id}/cancel"
    )

    assert cancelled.status_code == 200
    assert cancelled.get_json()["status"] == "cancelled"

    updated = pg_client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated["quantity"] == 10


def test_postgres_get_and_list_orders(pg_client):
    product = create_pg_product(pg_client)

    created = create_pg_order(pg_client, product["id"], quantity=1)
    assert created.status_code == 201

    order_id = created.get_json()["id"]

    retrieved = pg_client.get(f"/api/orders/{order_id}")
    assert retrieved.status_code == 200
    assert retrieved.get_json()["customer_name"] == (
        "PostgreSQL Test Customer"
    )

    listed = pg_client.get("/api/orders")
    assert listed.status_code == 200
    assert len(listed.get_json()) == 1


def test_postgres_order_rollback_preserves_all_stock(pg_client):
    first = create_pg_product(
        pg_client,
        quantity=10,
        sku="PG-ROLLBACK-001",
    )

    second_response = pg_client.post(
        "/api/products",
        json={
            "name": "Rollback Test Monitor",
            "sku": "PG-ROLLBACK-002",
            "description": "Rollback test",
            "price": "250.00",
            "quantity": 1,
        },
    )
    assert second_response.status_code == 201
    second = second_response.get_json()

    response = pg_client.post(
        "/api/orders",
        json={
            "customer_name": "Rollback Test Customer",
            "items": [
                {"product_id": first["id"], "quantity": 3},
                {"product_id": second["id"], "quantity": 5},
            ],
        },
    )

    assert response.status_code == 409

    first_updated = pg_client.get(
        f"/api/products/{first['id']}"
    ).get_json()

    second_updated = pg_client.get(
        f"/api/products/{second['id']}"
    ).get_json()

    assert first_updated["quantity"] == 10
    assert second_updated["quantity"] == 1