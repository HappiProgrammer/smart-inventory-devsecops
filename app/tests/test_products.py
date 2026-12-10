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
