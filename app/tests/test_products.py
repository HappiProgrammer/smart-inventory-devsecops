def valid_product():
    return {
        "name": "Laptop",
        "sku": "LAP-001",
        "description": "Development laptop",
        "price": "1250.00",
        "quantity": 10,
    }


def test_list_products_empty(client):
    response = client.get("/api/products")

    assert response.status_code == 200
    assert response.get_json() == []


def test_create_product(client):
    response = client.post("/api/products", json=valid_product())

    assert response.status_code == 201
    assert response.get_json()["sku"] == "LAP-001"


def test_get_product(client):
    created = client.post("/api/products", json=valid_product())
    product_id = created.get_json()["id"]

    response = client.get(f"/api/products/{product_id}")

    assert response.status_code == 200
    assert response.get_json()["name"] == "Laptop"


def test_duplicate_sku_returns_conflict(client):
    client.post("/api/products", json=valid_product())

    response = client.post("/api/products", json=valid_product())

    assert response.status_code == 409


def test_negative_quantity_is_rejected(client):
    product = valid_product()
    product["quantity"] = -5

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_delete_product(client):
    created = client.post("/api/products", json=valid_product())
    product_id = created.get_json()["id"]

    response = client.delete(f"/api/products/{product_id}")

    assert response.status_code == 204
    assert client.get(f"/api/products/{product_id}").status_code == 404


def test_update_product(client):
    product = client.post("/api/products", json=valid_product()).get_json()

    updated_data = {
        "name": "Updated Laptop",
        "sku": "LAP-002",
        "description": "Updated description",
        "price": "1500.00",
        "quantity": 20,
    }

    response = client.put(
        f"/api/products/{product['id']}",
        json=updated_data,
    )

    assert response.status_code == 200
    assert response.get_json()["name"] == "Updated Laptop"
    assert response.get_json()["price"] == "1500.00"
    assert response.get_json()["quantity"] == 20


def test_update_product_with_duplicate_sku_returns_conflict(client):
    first = client.post(
        "/api/products",
        json=valid_product(),
    ).get_json()

    second_data = valid_product()
    second_data["sku"] = "LAP-002"

    second = client.post(
        "/api/products",
        json=second_data,
    ).get_json()

    update_data = valid_product()
    update_data["sku"] = first["sku"]

    response = client.put(
        f"/api/products/{second['id']}",
        json=update_data,
    )

    assert response.status_code == 409


def test_update_nonexistent_product(client):
    response = client.put(
        "/api/products/9999",
        json=valid_product(),
    )

    assert response.status_code == 404


def test_delete_nonexistent_product(client):
    response = client.delete("/api/products/9999")

    assert response.status_code == 404


def test_create_product_reject_non_json_content(client):
    response = client.post(
        "/api/products",
        data="name=Laptop",
        content_type="text/plain",
    )

    assert response.status_code == 415


def test_update_product_reject_non_json_content(client):
    product = client.post(
        "/api/products",
        json=valid_product(),
    ).get_json()

    response = client.put(
        f"/api/products/{product['id']}",
        data="name=Updated",
        content_type="text/plain",
    )

    assert response.status_code == 415


def test_create_product_rejects_unkown_fields(client):
    product = valid_product()
    product["unexpected"] = "value"

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_create_product_rejects_invalid_price(client):
    product = valid_product()
    product["price"] = "not-a-number"

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_create_product_rejects_price_with_more_than_two_decimals(client):
    product = valid_product()
    product["price"] = "1250.123"

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_create_product_rejects_boolean_quantity(client):
    product = valid_product()
    product["quantity"] = True

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_create_product_rejects_empty_name(client):
    product = valid_product()
    product["name"] = "  "

    response = client.post("/api/products", json=product)

    assert response.status_code == 400


def test_create_product_rejects_non_object_json(client):
    response = client.post("/api/products", json=["invalid"])

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "Request body must be a JSON object."
    )


def test_create_product_rejects_missing_required_fields(client):
    response = client.post(
        "/api/products",
        json={"name": "Laptop"},
    )

    assert response.status_code == 400
    assert "Missing fields:" in response.get_json()["error"]


def test_create_product_rejects_invalid_description_type(client):
    product = valid_product()
    product["description"] = 123

    response = client.post("/api/products", json=product)

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "'description' must be a string or null."
    )


def test_create_product_rejects_invalid_price_type(client):
    product = valid_product()
    product["price"] = ["1250.00"]

    response = client.post("/api/products", json=product)

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "'price' must be a positive number."
    )


def test_create_product_rejects_zero_price(client):
    product = valid_product()
    product["price"] = "0"

    response = client.post("/api/products", json=product)

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "'price' must be greater than zero."
    )


def test_update_product_rejects_invalid_payload(client):
    product = client.post(
        "/api/products",
        json=valid_product(),
    ).get_json()

    response = client.put(
        f"/api/products/{product['id']}",
        json={"name": "Updated Laptop"},
    )

    assert response.status_code == 400
    assert "Missing fields:" in response.get_json()["error"]