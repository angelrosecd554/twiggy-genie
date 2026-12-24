
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from .models import Cart, CartItem, Dish, Restaurant, User
from .safety import dish_rejection_reason


MAX_ITEM_QUANTITY = 50


# ----------------------------------
# FIND THE USER'S ACTIVE CART
# ----------------------------------

def find_active_cart(db: Session, user: User):

    return db.scalar(
        select(Cart)
        .where(
            Cart.user_id == user.id,
            Cart.status == "ACTIVE"
        )
        .order_by(Cart.id.desc())
    )


# ----------------------------------
# CREATE A CART IF NONE EXISTS
# ----------------------------------

def get_or_create_cart(db: Session, user: User):

    cart = find_active_cart(db, user)

    if cart is None:
        cart = Cart(
            user_id=user.id,
            status="ACTIVE",
            version=1
        )

        db.add(cart)
        db.flush()

    return cart


# ----------------------------------
# GENERATE CART SUMMARY
# ----------------------------------

def get_cart_summary(db: Session, user: User):

    cart = find_active_cart(db, user)

    if cart is None:
        return {
            "cart_id": None,
            "status": "EMPTY",
            "version": 0,
            "restaurant_id": None,
            "items": [],
            "total_items": 0,
            "total_amount": 0,
            "default_budget": user.budget,
            "within_default_budget": True,
            "amount_over_default_budget": 0
        }

    rows = db.execute(
        select(CartItem, Dish, Restaurant)
        .join(Dish, CartItem.dish_id == Dish.id)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.id)
    ).all()

    items = []
    total_amount = 0
    total_quantity = 0

    for cart_item, dish, restaurant in rows:

        subtotal = dish.price * cart_item.quantity

        total_amount += subtotal
        total_quantity += cart_item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": cart_item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

    restaurant_id = rows[0][2].id if rows else None

    return {
        "cart_id": cart.id,
        "status": cart.status,
        "version": cart.version,
        "restaurant_id": restaurant_id,
        "items": items,
        "total_items": total_quantity,
        "total_amount": total_amount,
        "default_budget": user.budget,
        "within_default_budget": total_amount <= user.budget,
        "amount_over_default_budget": max(
            0, total_amount - user.budget
        )
    }


# ----------------------------------
# ADD A DISH TO THE CART
# ----------------------------------

def add_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1
):

    if quantity < 1 or quantity > MAX_ITEM_QUANTITY:
        raise HTTPException(
            status_code=422,
            detail="Quantity must be between 1 and 50."
        )

    dish = db.get(Dish, dish_id)

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found."
        )

    restaurant = db.get(Restaurant, dish.restaurant_id)

    # Reuse the centralized safety engine
    rejection_reason = dish_rejection_reason(
        dish, user, restaurant
    )

    if rejection_reason:
        raise HTTPException(
            status_code=409,
            detail=rejection_reason
        )

    try:
        cart = get_or_create_cart(db, user)

        # Enforce one restaurant per cart
        existing_restaurant_ids = set(
            db.scalars(
                select(Dish.restaurant_id)
                .join(CartItem, CartItem.dish_id == Dish.id)
                .where(CartItem.cart_id == cart.id)
            ).all()
        )

        if (
            existing_restaurant_ids
            and restaurant.id not in existing_restaurant_ids
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Your active cart contains food from another "
                    "restaurant. Remove those items first."
                )
            )

        existing_item = db.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.dish_id == dish.id
            )
        )

        if existing_item:
            new_quantity = existing_item.quantity + quantity

            if new_quantity > MAX_ITEM_QUANTITY:
                raise HTTPException(
                    status_code=422,
                    detail="Maximum quantity per dish is 50."
                )

            existing_item.quantity = new_quantity

        else:
            db.add(
                CartItem(
                    cart_id=cart.id,
                    dish_id=dish.id,
                    quantity=quantity
                )
            )

        cart.version += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_cart_summary(db, user)


# ----------------------------------
# UPDATE A DISH QUANTITY
# ----------------------------------

def update_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
):

    if quantity < 1 or quantity > MAX_ITEM_QUANTITY:
        raise HTTPException(
            status_code=422,
            detail="Quantity must be between 1 and 50."
        )

    cart = find_active_cart(db, user)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found."
        )

    cart_item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        )
    )

    if cart_item is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart."
        )

    dish = db.get(Dish, dish_id)
    restaurant = db.get(Restaurant, dish.restaurant_id)

    rejection_reason = dish_rejection_reason(
        dish, user, restaurant
    )

    if rejection_reason:
        raise HTTPException(
            status_code=409,
            detail=rejection_reason
        )

    try:
        cart_item.quantity = quantity
        cart.version += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_cart_summary(db, user)


# ----------------------------------
# REMOVE A DISH FROM THE CART
# ----------------------------------

def remove_cart_item(
    db: Session,
    user: User,
    dish_id: str
):

    cart = find_active_cart(db, user)

    if cart is None:
        raise HTTPException(
            status_code=404,
            detail="Active cart not found."
        )

    cart_item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        )
    )

    if cart_item is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found in your cart."
        )

    try:
        db.delete(cart_item)
        cart.version += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_cart_summary(db, user)
