from sqlalchemy import select

from src import db
from src.models import Order, OrderItem, Product


class OrderServiceError(Exception):
   """Base exception for order business logic."""


class OrderValidationError(OrderServiceError):
   """Raised when order input is invalid."""


class InsifficientStockError(OrderServiceError):
   """Raised when requested quantity exceeds available stock."""


class OrderNotFoundError(OrderServiceError):
   """Raised when an order does not exist."""


class ProductNotFoundError(OrderServiceError):
   """Raised when a requested product does not exists."""


class InvalidOrderStatusError(OrderServiceError):
   """Raised when an order cannot transition to the requested status."""


def create_order(customer_name, items):
    if not isinstance(customer_name, str) or not customer_name.strip():
         raise OrderValidationError("Customer name is required.")

    if not isinstance(items, list) or not items:
         raise OrderValidationError("At least one order item is requierd.")

    requested_items = {}

    for item in items:
        if not isinstance(item, dict):
            raise OrderValidationError("Each order item must be an object.")

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        if isinstance(product_id, bool) or not isinstance(product_id, int):
            raise OrderValidationError("Product ID must be an integer.")

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise OrderValidationError("Quantity must be an integer.")

        if product_id <= 0 or quantity <= 0:
            raise OrderValidationError(
                "Product ID and quantity must be greater than zero."
            )

        if product_id in requested_items:
            raise OrderValidationError(
                "A product cannot appear more than once in an order."
            )

         requested_items[product_id] = quantity

    try: 
        products = db.session.scalars(
            select(Product)
            .where(Product.id.in_(requested_items))
            .order_by(Product.id)
            .with_for_update()
        ).all()

        products_by_id = {product.id: product for product in products}

        for product_id, quantity in requested_items.items():
            product = products_by_id.get(product_id)

            if product is None:
                raise ProductNotFoundError(
                    f:Product {product_id} was not found."
                )

            if product.quantity < quantity:
                raise InsufficientStockError(
                    f"Insufficient stock for SKU {product.sku}."

        order = Order(
            customer_name=customer_name.strip(),
            status="pending",
        )

        db.session.add(order)
        db.session.flush()

        for product_id, quantity in requested_items.items():
            product = products_by_id[product_id]

            product.quantity -= quantity

            order.items.append(
                 OrderItem(
                      product_id=product.id,
                      quantity=quantity,
                      unit_price=product.price,
                  )
             )

         db.session.commit()
         return order

    except Exception: 
         db.session.rollback()
         raise


def cancel_order(order_id):
    try:
        order = db.session.scalar(
             select(Order)
             .where(Order.id == order_id)
             .with_for_update()
        )

        if order is None:
            raise OrderNotFoundError("Order not found.")

        if order.status == "cancelled":
            return order

        if order.status == "completed":
            raise InvalidOrderStatusError(
                "Completed orders cannot be cancelled."
            )

         product_ids = [item.product_id for item in order.items]
  
         products = db.session.scalars(
               select(Product)
               .where(Product.id.in_(product_ids))
               .order_by(Product.id)
               .with_for_update()
         ).all()
 
         products_by_id = {product.id: product for product in products}

         for item in order.items:
             product = product_by_id.get(item.product_id)
 
             if product is None: 
                 raise ProductNotFoundError(
                     f"Product {item.product_id} was not found."
                 )

             product.quantity += item.quantity

         order.status = "cancelled"
 
         db.session.commit()
         return order
    
    except Exception:
         db.session.rollback()
         raise
