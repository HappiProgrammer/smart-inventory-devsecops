import pytest

from src import db
from src.models import Order
from src.services.order_services import OrderValidationError, create_order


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

    updated_product = client.get(f"/api/products/{product['id']}").get_json()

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

    updated_product = client.get(f"/api/products/{product['id']}").get_json()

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

    cancelled_order = client.post(f"/api/orders/{order_id}/cancel")

    assert cancelled_order.status_code == 200
    assert cancelled_order.get_json()["status"] == "cancelled"

    updated_product = client.get(f"/api/products/{product['id']}").get_json()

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

    updated_product = client.get(f"/api/products/{product['id']}").get_json()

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


@pytest.mark.parametrize(
    ("customer_name", "items", "expected_error"),
    [
        ("", [{"product_id": 1, "quantity": 1}], "Customer name is required."),
        ("John", [], "At least one order item is required."),
        ("John", "invalid", "At least one order item is required."),
        ("John", [None], "Each order item must be an object."),
        (
            "John",
            [{"product_id": True, "quantity": 1}],
            "Product ID must be an integer.",
        ),
        (
            "John",
            [{"product_id": 1, "quantity": True}],
            "Quantity must be an integer.",
        ),
        (
            "John",
            [{"product_id": 0, "quantity": 1}],
            "Product ID and quantity must be greater than zero.",
        ),
        (
            "John",
            [{"product_id": 1, "quantity": 0}],
            "Product ID and quantity must be greater than zero.",
        ),
        (
            "John",
            [
                {"product_id": 1, "quantity": 1},
                {"product_id": 1, "quantity": 2},
            ],
            "A product cannot appear more than once in an order.",
        ),
    ],
)
def test_create_order_rejects_invalid_input(app, customer_name, items, expected_error):
    with app.app_context():
        with pytest.raises(OrderValidationError, match=expected_error):
            create_order(customer_name, items)


def test_cancel_completed_order_is_rejected(client):
    product = create_test_product(client)

    order = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [{"product_id": product["id"], "quantity": 1}],
        },
    ).get_json()

    with client.application.app_context():
        existing_order = db.session.get(Order, order["id"])
        existing_order.status = "completed"
        db.session.commit()

    response = client.post(f"/api/orders/{order['id']}/cancel")

    assert response.status_code == 409
    assert "Completed orders cannot be cancelled." in response.get_json()["error"]


def test_create_order_rolls_back_when_later_item_has_insufficient_stock(client):
    first_product = create_test_product(client, quantity=10)

    second_response = client.post(
        "/api/products",
        json={
            "name": "Monitor",
            "sku": "MON-002",
            "description": "Test monitor",
            "price": "250.00",
            "quantity": 1,
        },
    )
    assert second_response.status_code == 201
    second_product = second_response.get_json()

    response = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [
                {
                    "product_id": first_product["id"],
                    "quantity": 3,
                },
                {
                    "product_id": second_product["id"],
                    "quantity": 5,
                },
            ],
        },
    )

    assert response.status_code == 409

    first_updated = client.get(
        f"/api/products/{first_product['id']}"
    ).get_json()

    second_updated = client.get(
        f"/api/products/{second_product['id']}"
    ).get_json()

    assert first_updated["quantity"] == 10
    assert second_updated["quantity"] == 1

    orders_response = client.get("/api/orders")
    assert orders_response.status_code == 200
    assert orders_response.get_json() == []


def test_create_order_rejects_non_json_content(client):
    response = client.post(
        "/api/orders",
        data="customer_name=John",
        content_type="text/plain",
    )

    assert response.status_code == 415
    assert response.get_json()["error"] == (
        "Content-Type must be application/json."
    )


def test_create_order_rejects_non_object_json(client):
    response = client.post(
        "/api/orders",
        json=["invalid"],
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "Request body must be a JSON object."
    )


def test_create_order_rejects_invalid_input_through_api(client):
    response = client.post(
        "/api/orders",
        json={
            "customer_name": "",
            "items": [{"product_id": 1, "quantity": 1}],
        },
    )

    assert response.status_code == 400


def test_create_order_returns_not_found_for_missing_product(client):
    response = client.post(
        "/api/orders",
        json={
            "customer_name": "John Doe",
            "items": [{"product_id": 9999, "quantity": 1}],
        },
    )

    assert response.status_code == 404


def test_get_nonexistent_order(client):
    response = client.get("/api/orders/9999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Order not found."


def test_cancel_nonexistent_order(client):
    response = client.post("/api/orders/9999/cancel")

    assert response.status_code == 404