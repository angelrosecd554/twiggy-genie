
import time
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session
from fastapi import HTTPException

from .models import (
    Cart,
    CartItem,
    Confirmation,
    Dish,
    Restaurant,
    Order,
    OrderItem,
    User
)

from .cart import find_active_cart
from .safety import dish_rejection_reason


CONFIRMATION_TTL_SECONDS = 300
HIGH_VALUE_LIMIT = 2000

ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]


# ----------------------------------
# GET AND VALIDATE CART CONTENTS
# ----------------------------------

def get_validated_cart(db: Session, user: User):

    cart = find_active_cart(db, user)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="No active cart found."
        )

    rows = db.execute(
        select(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.id)
    ).all()

    if not rows:
        raise HTTPException(
            status_code=409,
            detail="Your cart is empty."
        )

    restaurant_ids = set()
    total_amount = 0
    validated_items = []

    for cart_item, dish, restaurant in rows:

        reason = dish_rejection_reason(
            dish, user, restaurant
        )

        if reason:
            raise HTTPException(
                status_code=409,
                detail=reason
            )

        restaurant_ids.add(restaurant.id)

        subtotal = dish.price * cart_item.quantity
        total_amount += subtotal

        validated_items.append({
            "cart_item": cart_item,
            "dish": dish,
            "restaurant": restaurant,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=409,
            detail="An order must contain dishes from one restaurant."
        )

    return cart, validated_items, total_amount


# ----------------------------------
# PREVIEW ORDER
# ----------------------------------

def preview_order(db: Session, user: User):

    cart, items, total_amount = get_validated_cart(db, user)

    now = int(time.time())

    confirmation_id = str(uuid4())

    confirmation = Confirmation(
        id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        total_amount=total_amount,
        expires_at=now + CONFIRMATION_TTL_SECONDS
    )

    try:
        db.add(confirmation)
        db.commit()

    except Exception:
        db.rollback()
        raise

    restaurant = items[0]["restaurant"]

    item_summary = [
        {
            "dish_id": item["dish"].id,
            "dish_name": item["dish"].name,
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
            "subtotal": item["subtotal"]
        }
        for item in items
    ]

    requires_extra_approval = total_amount > HIGH_VALUE_LIMIT

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": CONFIRMATION_TTL_SECONDS,
        "expires_at": confirmation.expires_at,
        "cart_id": cart.id,
        "cart_version": cart.version,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": item_summary,
        "total_amount": total_amount,
        "currency": "INR",
        "requires_user_confirmation": True,
        "requires_additional_confirmation": requires_extra_approval,
        "additional_confirmation_message": (
            "This order exceeds ₹2,000. Ask the customer for "
            "additional explicit approval."
            if requires_extra_approval
            else None
        )
    }


# ----------------------------------
# PLACE ORDER
# ----------------------------------

def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
    high_value_approved: bool = False
):

    now = int(time.time())

    # Find confirmation
    confirmation = db.get(Confirmation, confirmation_id)

    if confirmation is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid confirmation ID."
        )

    # Verify ownership
    if confirmation.user_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="This confirmation belongs to another user."
        )

    # Check whether confirmation is already consumed
    if confirmation.consumed_at is not None:
        raise HTTPException(
            status_code=409,
            detail="This confirmation has already been used."
        )

    # Check expiry
    if confirmation.expires_at <= now:
        raise HTTPException(
            status_code=409,
            detail="Confirmation has expired. Preview your cart again."
        )

    # Check current cart
    cart = db.get(Cart, confirmation.cart_id)

    if cart is None or cart.user_id != user.id:
        raise HTTPException(
            status_code=409,
            detail="The confirmed cart is no longer available."
        )

    if cart.status != "ACTIVE":
        raise HTTPException(
            status_code=409,
            detail="This cart is no longer active."
        )

    if cart.version != confirmation.cart_version:
        raise HTTPException(
            status_code=409,
            detail="Your cart has changed. Preview the order again."
        )

    # Revalidate all dishes and recalculate the total
    validated_cart, items, total_amount = get_validated_cart(
        db, user
    )

    if validated_cart.id != confirmation.cart_id:
        raise HTTPException(
            status_code=409,
            detail="Cart mismatch. Preview your cart again."
        )

    if total_amount != confirmation.total_amount:
        raise HTTPException(
            status_code=409,
            detail="Cart total has changed. Preview again."
        )

    # Extra confirmation for orders above ₹2,000
    if total_amount > HIGH_VALUE_LIMIT and not high_value_approved:
        raise HTTPException(
            status_code=409,
            detail=(
                "Additional explicit approval is required "
                "for orders above ₹2,000."
            )
        )

    restaurant = items[0]["restaurant"]

    # Atomically consume this confirmation.
    # This helps prevent the same ID from creating two orders.
    result = db.execute(
        update(Confirmation)
        .where(
            Confirmation.id == confirmation_id,
            Confirmation.user_id == user.id,
            Confirmation.consumed_at.is_(None),
            Confirmation.expires_at > now
        )
        .values(consumed_at=now)
    )

    if result.rowcount != 1:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Confirmation is invalid or has already been used."
        )

    try:
        # Create the order
        order = Order(
            user_id=user.id,
            restaurant_id=restaurant.id,
            status="PLACED",
            total_amount=total_amount,
            delivery_address=user.address
        )

        db.add(order)
        db.flush()

        # Save snapshots of ordered items
        for item in items:

            dish = item["dish"]

            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=dish.id,
                    dish_name=dish.name,
                    unit_price=dish.price,
                    quantity=item["quantity"]
                )
            )

        # Close the cart so it cannot be ordered twice
        cart.status = "ORDERED"
        cart.version += 1

        db.commit()

        return {
            "message": "Order placed successfully.",
            "order_id": order.id,
            "status": order.status,
            "restaurant_name": restaurant.name,
            "total_amount": total_amount,
            "currency": "INR"
        }

    except Exception:
        db.rollback()
        raise


# ----------------------------------
# GET ORDER DETAILS
# ----------------------------------

def get_order_details(
    db: Session,
    user: User,
    order_id: int
):

    order = db.get(Order, order_id)

    if order is None or order.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    rows = db.scalars(
        select(OrderItem).where(
            OrderItem.order_id == order.id
        )
    ).all()

    restaurant = db.get(Restaurant, order.restaurant_id)

    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": restaurant.name,
        "status": order.status,
        "total_amount": order.total_amount,
        "created_at": order.created_at.isoformat(),
        "items": [
            {
                "dish_id": item.dish_id,
                "dish_name": item.dish_name,
                "unit_price": item.unit_price,
                "quantity": item.quantity
            }
            for item in rows
        ]
    }


# ----------------------------------
# ORDER STATUS SIMULATOR
# ----------------------------------

def advance_order_status(
    db: Session,
    user: User,
    order_id: int
):

    order = db.get(Order, order_id)

    if order is None or order.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order.status in ("CANCELLED", "DELIVERED"):
        return get_order_details(db, user, order_id)

    current_index = ORDER_STATUSES.index(order.status)

    if current_index < len(ORDER_STATUSES) - 1:
        order.status = ORDER_STATUSES[current_index + 1]

        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

    return get_order_details(db, user, order_id)


# ----------------------------------
# CANCEL ORDER
# ----------------------------------

def cancel_order(
    db: Session,
    user: User,
    order_id: int
):

    order = db.get(Order, order_id)

    if order is None or order.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found."
        )

    if order.status not in ("PLACED", "ACCEPTED"):
        raise HTTPException(
            status_code=409,
            detail="This order can no longer be cancelled."
        )

    try:
        order.status = "CANCELLED"
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order cancelled successfully."
    }
