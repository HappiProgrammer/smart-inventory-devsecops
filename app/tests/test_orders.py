from decimal import Decimal

from src import db
from src.models import Order, Product


def create_test_product(client, quantity=10):
    response = client.post(
        "/api/products",
        json={
            "name": "Laptop",
            "sku": "LAP-001",
            "description": "Test laptop",
            "price": "1240.00",
            "quantity": quantity,
        },
    )
    assert response.status_code == 201
    return response.get_json()


def test_create_order_and_deduct_stock(client):
    product = create_test_product(client)

    response = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3,
                }
            ],
        },
    )

    assert response.status_code == 201
    assert response.get_json()["status"] == "pending"

    updated_product = client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated_product["quantity"] == 7


def test_order_rejects_insufficient_stock(client):
    product = create_test_product(client, quantity=2)

    response = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 5,
                }
            ],
        },
    )

    assert response.status_code == 409

    updated_product = client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated_product["quantity"] == 2


def test_order_rejects_nonexisten_product(client):
    response = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": 9999,
                    "quantity": 1,
                }
            ],
        },
    )

    assert response.status_code == 404


def test_cancel_order_restores_stock(client):
    product = create_test_product(client, quantity=10)


    created_order = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 4,
                }
            ],
        },
    )

    order_id = created_order.get_json()["id"]

    cancelled_order = client.post(
        f"/api/orders/{order_id}/cancel"
    )

    assert cancelled_order.status_code == 200
    assert cancelled_order.get_json()["status"] == "cancelled"

    updated_product = client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated_product["quantity"] == 10


def test_cancelling_order_twice_does_not_restore_stock_twice(client):
    product = create_test_product(client, quantity=10)

    order = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 3,
                }
            ],
        },
    ).get_json()

    order_id = order["id"]

    client.post(f"/api/orders/{order_id}/cancel")
    second_cancel = client.post(f"/api/orders/{order_id}/cancel")

    assert second_cancel.status_code == 200

    updated_product = client.get(
        f"/api/products/{product['id']}"
    ).get_json()

    assert updated_product["quantity"] == 10


def test_get_order(client):
    product = create_test_product(client)

    created = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1,
                }
            ],
        },
    )

    order_id = created.get_json()["id"]

    response = client.get(f"/api/orders/{order_id}")

    assert response.status_code == 200
    assert response.get_json()["customer_name"] == "John Doe"


def test_list_order(client):
    product = create_test_product(client)

    client.post(
        "/api/orders",
        json={
            "customer_name": "Jane Doe",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 1,
                }
            ],
        },
    )

    response = client.get("/api/orders")

    assert response.status_code == 200
    assert len(response.get_json()) == 1