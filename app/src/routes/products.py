from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from src import db
from src.models import Product

products_bp = Blueprint("products", __name__, url_prefix="/api/products")

ALLOWED_FIELDS = {"name", "sku", "description", "price", "quantity"}


def product_to_dict(product):
    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "description": product.description,
        "price": str(product.price),
        "quantity": product.quantity,
        "created_at": product.created_at.isoformat(),
        "updated_at": product.updated_at.isoformat(),
    }


def validate_product_data(data, partial=False):
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object."

    unknown_fields = set(data) - ALLOWED_FIELDS
    if unknown_fields:
        return None, f"Unknown fields: {', '.join(sorted(unknown_fields))}"

    required_fields = {"name", "sku", "price", "quantity"}
    if not partial:
        missing_fields = required_fields - set(data)
        if missing_fields:
            return None, f"Missing fields: {', '.join(sorted(missing_fields))}"

    validated = {}

    for field in ("name", "sku"):
        if field in data:
            value = data[field]
            if not isinstance(value, str) or not value.strip():
                return None, f"'{field}' must be a non-empty string."
            validated[field] = value.strip()

    if "description" in data:
        description = data["description"]
        if description is not None and not isinstance(description, str):
            return None, "'description' must be a string or null."
        validated["description"] = description

    if "price" in data:
        value = data["price"]
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            return None, "'price' must be a positive number."

        try:
            price = Decimal(str(value))
        except InvalidOperation:
            return None, "'price' must be a valid decimal number."

        if not price.is_finite() or price <= 0:
            return None, "'price' must be greater than zero."

        if price.as_tuple().exponent < -2:
            return None, "'price' supports at most two decimal places."

        validated["price"] = price

    if "quantity" in data:
        quantity = data["quantity"]
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            return None, "'quantity' must be an integer."
        if quantity < 0:
            return None, "'quantity' cannot be negative."
        validated["quantity"] = quantity

    return validated, None


@products_bp.get("")
def list_products():
    products = Product.query.order_by(Product.id.asc()).all()
    return jsonify([product_to_dict(product) for product in products]), 200


@products_bp.post("")
def create_product():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json."}), 415

    data, error = validate_product_data(request.get_json(silent=True))
    if error:
        return jsonify({"error": error}), 400

    product = Product(**data)
    db.session.add(product)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A product with this SKU already exists."}), 409

    return jsonify(product_to_dict(product)), 201


@products_bp.get("/<int:product_id>")
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found."}), 404

    return jsonify(product_to_dict(product)), 200


@products_bp.put("/<int:product_id>")
def update_product(product_id):
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json."}), 415

    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found."}), 404

    data, error = validate_product_data(
        request.get_json(silent=True),
        partial=False,
    )
    if error:
        return jsonify({"error": error}), 400

    for field, value in data.items():
        setattr(product, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A product with this SKU already exists."}), 409

    return jsonify(product_to_dict(product)), 200


@products_bp.delete("/<int:product_id>")
def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "Product not found."}), 404

    db.session.delete(product)
    db.session.commit()

    return "", 204
