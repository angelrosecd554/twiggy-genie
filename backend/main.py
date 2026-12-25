
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from .database import get_db
from .models import Restaurant, Dish

from uuid import uuid4

from .models import User
from .schemas import EvalTokenRequest, EvalTokenResponse
from .auth import create_access_token, get_current_user

from .search import search_available_dishes

from .cart import (
    get_cart_summary,
    add_cart_item,
    update_cart_item,
    remove_cart_item
)

from .schemas import AddCartItemRequest, UpdateCartItemRequest


from .orders import (
    preview_order,
    place_order,
    get_order_details,
    advance_order_status,
    cancel_order
)

from .schemas import PlaceOrderRequest

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from .mcp_server import mcp

from pathlib import Path
from fastapi.staticfiles import StaticFiles

from .schemas import ChatRequest, ChatResponse
from .agent import run_genie_chat
import logging


# Create MCP Streamable HTTP application
mcp_http_app = mcp.streamable_http_app()


# Manage MCP session lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:

    async with mcp.session_manager.run():
        yield


# Create the FastAPI application
app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="Backend API for Twiggy food delivery platform",
    version="1.0.0",
    lifespan=lifespan
)



# Health check
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Twiggy Genie"
    }


# Search restaurants
@app.get("/api/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = Query(default=0, ge=0, le=5),
    is_open: bool | None = None,
    db: Session = Depends(get_db)
):
    query = select(Restaurant)

    if city:
        query = query.where(
            func.lower(Restaurant.city) == city.lower()
        )

    if cuisine:
        query = query.where(
            func.lower(Restaurant.cuisine) == cuisine.lower()
        )

    if min_rating:
        query = query.where(Restaurant.rating >= min_rating)

    if is_open is not None:
        query = query.where(Restaurant.is_open == is_open)

    results = db.scalars(
        query.order_by(Restaurant.rating.desc())
    ).all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": r.is_open,
            "price_band": r.price_band
        }
        for r in results
    ]


# Get a restaurant's menu
@app.get("/api/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = db.scalars(
        select(Dish).where(
            Dish.restaurant_id == restaurant_id
        )
    ).all()

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "is_open": restaurant.is_open,
        "dishes": [
            {
                "id": d.id,
                "name": d.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": d.allergens,
                "price": d.price,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating
            }
            for d in dishes
        ]
    }


# ----------------------------------
# EVALUATION TOKEN ENDPOINT
# ----------------------------------

@app.post("/api/eval/token", response_model=EvalTokenResponse)
def create_eval_token(
    profile: EvalTokenRequest,
    db: Session = Depends(get_db)
):

    # Create a fresh user for every evaluation request
    user = User(
        name="Evaluation User",
        email=f"eval-{uuid4().hex}@twiggy.local",
        city=profile.city,
        diet=profile.diet,
        allergens=profile.allergens,
        budget=profile.budget
    )

    try:
        db.add(user)
        db.flush()

        # Generate token using the newly assigned user ID
        token = create_access_token(user.id)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return EvalTokenResponse(token=token)


# ----------------------------------
# CHECK AUTHENTICATED USER PROFILE
# ----------------------------------

@app.get("/api/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):

    return {
        "user_id": current_user.id,
        "name": current_user.name,
        "city": current_user.city,
        "diet": current_user.diet,
        "allergens": current_user.allergens,
        "budget": current_user.budget
    }
    
    
    
# ----------------------------------
# SEARCH SAFE AND AVAILABLE DISHES
# ----------------------------------

@app.get("/api/search/dishes")
def search_dishes(
    cuisine: str | None = None,
    max_price: int | None = Query(default=None, gt=0),
    min_rating: float = Query(default=0, ge=0, le=5),
    max_eta_minutes: int | None = Query(default=None, gt=0),
    min_spice_level: int | None = Query(default=None, ge=1, le=5),
    limit: int = Query(default=20, ge=1, le=50),

    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    try:
        results = search_available_dishes(
            db=db,
            user=current_user,
            cuisine=cuisine,
            max_price=max_price,
            min_rating=min_rating,
            max_eta_minutes=max_eta_minutes,
            min_spice_level=min_spice_level,
            limit=limit
        )

        return results

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

# ----------------------------------
# GEMINI AI CHAT ENDPOINT
# ----------------------------------

@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_genie(
    payload: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user)
):

    # Extract the authenticated JWT
    authorization = request.headers.get("Authorization", "")

    scheme, _, access_token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not access_token.strip():

        raise HTTPException(
            status_code=401,
            detail="Authentication token is missing."
        )


    # Build verified user profile context
    profile = {
        "city": current_user.city,
        "diet": current_user.diet,
        "allergens": current_user.allergens or [],
        "budget": current_user.budget
    }


    # Convert conversation history into dictionaries
    history = [
        message.model_dump()
        for message in payload.history
    ]


    # Find the mounted MCP endpoint
    mcp_url = (
        f"{str(request.base_url).rstrip('/')}/mcp"
    )


    try:

        result = await run_genie_chat(

            access_token=access_token.strip(),

            message=payload.message,

            profile=profile,

            mcp_url=mcp_url,

            history=history

        )

        return ChatResponse(**result)


    except Exception:

        logging.exception(
            "Gemini chat request failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Genie couldn't process your message. "
                "Please try again."
            )
        )

# ----------------------------------
# VIEW AUTHENTICATED USER CART
# ----------------------------------

@app.get("/api/cart")
def view_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return get_cart_summary(db, current_user)


# ----------------------------------
# ADD DISH TO CART
# ----------------------------------

@app.post("/api/cart/items")
def add_item_to_cart(
    request: AddCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return add_cart_item(
        db=db,
        user=current_user,
        dish_id=request.dish_id,
        quantity=request.quantity
    )


# ----------------------------------
# UPDATE CART QUANTITY
# ----------------------------------

@app.patch("/api/cart/items/{dish_id}")
def change_cart_quantity(
    dish_id: str,
    request: UpdateCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return update_cart_item(
        db=db,
        user=current_user,
        dish_id=dish_id,
        quantity=request.quantity
    )


# ----------------------------------
# REMOVE DISH FROM CART
# ----------------------------------

@app.delete("/api/cart/items/{dish_id}")
def delete_cart_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    return remove_cart_item(
        db=db,
        user=current_user,
        dish_id=dish_id
    )



# ----------------------------------
# PREVIEW ORDER
# ----------------------------------

@app.post("/api/orders/preview")
def preview_customer_order(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return preview_order(db, current_user)


# ----------------------------------
# PLACE ORDER
# ----------------------------------

@app.post("/api/orders/place")
def place_customer_order(
    request: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return place_order(
        db=db,
        user=current_user,
        confirmation_id=request.confirmation_id,
        high_value_approved=request.high_value_approved
    )


# ----------------------------------
# TRACK ORDER
# ----------------------------------

@app.get("/api/orders/{order_id}")
def track_customer_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_order_details(db, current_user, order_id)


# ----------------------------------
# SIMULATE ORDER STATUS
# ----------------------------------

@app.post("/api/orders/{order_id}/simulate")
def simulate_customer_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return advance_order_status(
        db, current_user, order_id
    )


# ----------------------------------
# CANCEL ORDER
# ----------------------------------

@app.post("/api/orders/{order_id}/cancel")
def cancel_customer_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return cancel_order(
        db, current_user, order_id
    )



# ==================================
# FRONTEND STATIC HOSTING
# ==================================

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/app",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)


# ==================================
# MCP STREAMABLE HTTP MOUNT
# ==================================

# This must remain the final mount
app.mount("/", mcp_http_app)
