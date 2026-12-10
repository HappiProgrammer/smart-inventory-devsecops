from flask import Blueprint, jsonify, request
from sqlalchemy import select

from src import db
from src.models import Order
from src.services.order_services import (
    OrderNotFoundError,
    OrderValidationError,
    ProductNotFoundError,
    InsufficientStockError,
    InvalidOrderStatusError,
    create_order,
    cancel_order,
)

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


def order_to_dict(order):
    return {
         "id": order.id,
         "customer_name": order.customer_name,
         "status": order.status,
         "created_at": order.created_at.isoformat(),
         "items": [
             {
                 "product_id": item.product_id,
                 "product_name": item.product.name,
                 "sku": item.product.sku,
                 "quantity": item.quantity,
                 "unit_price": str(item.unit_price),
             }
             for item in order.items
         ],
    }


@orders_bp.get("")
def list_orders():
    orders = db.session.scalars(
        select(Order).order_by(Order.id.desc())
    ).all()

    return jsonify([order_to_dict(order) for order in orders]), 200

@orders_bp.post("")
def create_order_route():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json."}), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    try:
        order = create_order(
            customer_name=data.get("customer_name"),
            items=data.get("items"),
        )
        return jsonify(order_to_dict(order)), 201

    except OrderValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except ProductNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except InsufficientStockError as exc:
        return jsonify({"error": str(exc)}), 409


@orders_bp.get("/<int:order_id>")
def get_order(order_id):
    order = db.session.get(Order, order_id)

    if order is None:
        return jsonify({"error": "Order not found."}), 404

    return jsonify(order_to_dict(order)), 200

@orders_bp.post("/<int:order_id>/cancel")
def cancel_order_route(order_id):
    try: 
        order = cancel_order(order_id)
        return jsonify(order_to_dict(order)), 200

    except OrderNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except (InvalidOrderStatusError, ProductNotFoundError) as exc:
        return jsonify({"error": str(exc)}), 409