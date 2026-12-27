
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .database import get_db
from .models import Restaurant, Dish

from uuid import uuid4

from .models import User, Confirmation
from .schemas import (
    EvalTokenRequest,
    EvalTokenResponse,
    SignupRequest,
    LoginRequest,
    AuthResponse
)
from .auth import (
    create_access_token,
    get_current_user,
    get_jwt_settings,
    hash_password,
    verify_password
)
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
    cancel_order,
    get_validated_cart
)

from .schemas import PlaceOrderRequest

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from .mcp_server import mcp

from pathlib import Path
from fastapi.staticfiles import StaticFiles

from .schemas import (
    ChatRequest,
    ChatResponse,
    ChatToolActivity
)
from .agent import (
    run_genie_chat,
    place_order_via_mcp
)
import logging

import time
import hmac
import hashlib

import os

from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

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

# Configure allowed frontend origins
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000"
    ).split(",")
    if origin.strip()
]

# Enable CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
# USER SIGNUP ENDPOINT
# ----------------------------------

@app.post(
    "/api/auth/signup",
    response_model=AuthResponse,
    status_code=201
)
def signup_user(
    payload: SignupRequest,
    db: Session = Depends(get_db)
):

    # Check whether the email already exists
    existing_user = db.scalar(
        select(User).where(
            func.lower(User.email) == payload.email
        )
    )

    if existing_user:

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    # Create a new user with a securely hashed password
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        address=payload.address,
        city=payload.city,
        diet=payload.diet,
        allergens=payload.allergens,
        budget=payload.budget
    )

    try:

        db.add(user)
        db.flush()

        # Generate JWT for the new user
        token = create_access_token(user.id)

        db.commit()

        return AuthResponse(token=token)

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    except Exception:

        db.rollback()
        raise


# ----------------------------------
# USER LOGIN ENDPOINT
# ----------------------------------

@app.post(
    "/api/auth/login",
    response_model=AuthResponse
)
def login_user(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):

    # Find the account using its email
    user = db.scalar(
        select(User).where(
            func.lower(User.email) == payload.email
        )
    )

    # Keep the error message generic
    if user is None or not user.password_hash:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Verify the submitted password
    try:

        password_valid = verify_password(
            payload.password,
            user.password_hash
        )

    except Exception:

        password_valid = False

    if not password_valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Generate a fresh access token
    token = create_access_token(user.id)

    return AuthResponse(token=token)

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
# CHAT ORDER APPROVAL HELPERS
# ----------------------------------

def _normalize_approval_message(message: str) -> str:

    normalized = message.strip().lower()

    for character in ",.!?":
        normalized = normalized.replace(character, "")

    return " ".join(normalized.split())


def _is_explicit_approval(message: str) -> bool:

    approved_phrases = {
        "yes",
        "yes please",
        "yeah",
        "yep",
        "sure",
        "go ahead",
        "confirm",
        "confirm order",
        "proceed",
        "proceed with order",
        "place it",
        "place my order",
        "yes place it",
        "yes place my order",
        "yes confirm",
        "i approve",
        "i approve the order"
    }

    return _normalize_approval_message(message) in approved_phrases


def _is_explicit_rejection(message: str) -> bool:

    rejected_phrases = {
        "no",
        "no thanks",
        "no please",
        "cancel",
        "cancel order",
        "not now",
        "stop",
        "do not place it",
        "dont place it"
    }

    return _normalize_approval_message(message) in rejected_phrases


def _create_high_value_approval_token(
    user_id: int,
    confirmation_id: str
) -> str:

    expires_at = int(time.time()) + 120

    token_payload = (
        f"{user_id}:{confirmation_id}:{expires_at}"
    )

    secret, _, _ = get_jwt_settings()
    secret = secret.encode("utf-8")

    signature = hmac.new(
        secret,
        token_payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return f"{expires_at}.{signature}"


def _verify_high_value_approval_token(
    token: str,
    user_id: int,
    confirmation_id: str
) -> bool:

    try:

        expires_text, supplied_signature = token.split(".", 1)

        expires_at = int(expires_text)

    except (ValueError, AttributeError):

        raise HTTPException(
            status_code=403,
            detail="Invalid high-value approval token."
        )

    if expires_at <= int(time.time()):

        raise HTTPException(
            status_code=409,
            detail="High-value approval has expired. Please preview your order again."
        )

    token_payload = (
        f"{user_id}:{confirmation_id}:{expires_at}"
    )

    secret, _, _ = get_jwt_settings()
    secret = secret.encode("utf-8")

    expected_signature = hmac.new(
        secret,
        token_payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        supplied_signature,
        expected_signature
    ):

        raise HTTPException(
            status_code=403,
            detail="High-value approval could not be verified."
        )

    return True

# ----------------------------------
# GEMINI AI CHAT ENDPOINT
# ----------------------------------

@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_genie(
    payload: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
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

    confirmation_id = (
        payload.confirmation_id.strip()
        if payload.confirmation_id
        else None
    )

    # Approval token cannot exist without a confirmation ID
    if payload.high_value_approval_token and not confirmation_id:

        raise HTTPException(
            status_code=400,
            detail="A confirmation ID is required."
        )

    # ----------------------------------
    # HANDLE PENDING ORDER APPROVAL
    # ----------------------------------

    if confirmation_id:

        confirmation = db.get(
            Confirmation,
            confirmation_id
        )

        if confirmation is None:

            raise HTTPException(
                status_code=404,
                detail="Order confirmation not found. Preview your cart again."
            )

        if confirmation.user_id != current_user.id:

            raise HTTPException(
                status_code=403,
                detail="This confirmation belongs to another user."
            )

        # Handle explicit rejection
        if _is_explicit_rejection(payload.message):

            if confirmation.consumed_at is None:

                confirmation.expires_at = int(time.time())

                db.commit()

            return ChatResponse(
                reply="No problem! Your order was not placed. You can continue editing your cart.",
                approval_cancelled=True
            )

        # Do not interpret unrelated messages as approval
        if not _is_explicit_approval(payload.message):

            db.rollback()

            return ChatResponse(
                reply="Your order is waiting for confirmation. Please reply 'yes' to proceed or 'no' to cancel."
            )

        # Check whether confirmation has already been used
        if confirmation.consumed_at is not None:

            raise HTTPException(
                status_code=409,
                detail="This confirmation has already been used."
            )

        # Check confirmation expiry
        if confirmation.expires_at <= int(time.time()):

            raise HTTPException(
                status_code=409,
                detail="Your order preview has expired. Please preview your cart again."
            )

        # Revalidate the current cart
        cart, items, total_amount = get_validated_cart(
            db,
            current_user
        )

        if cart.id != confirmation.cart_id:

            raise HTTPException(
                status_code=409,
                detail="Your cart has changed. Please preview your order again."
            )

        if cart.version != confirmation.cart_version:

            raise HTTPException(
                status_code=409,
                detail="Your cart has changed. Please preview your order again."
            )

        if total_amount != confirmation.total_amount:

            raise HTTPException(
                status_code=409,
                detail="Your order total has changed. Please preview your cart again."
            )

        # ----------------------------------
        # SECOND APPROVAL FOR HIGH-VALUE ORDERS
        # ----------------------------------

        high_value_approved = False

        if total_amount > 2000:

            # First approval: issue a separate token
            if not payload.high_value_approval_token:

                db.rollback()

                approval_token = (
                    _create_high_value_approval_token(
                        user_id=current_user.id,
                        confirmation_id=confirmation_id
                    )
                )

                return ChatResponse(
                    reply=(
                        f"Your order total is ₹{total_amount}. "
                        "Because this exceeds ₹2,000, I need one "
                        "additional explicit approval. Please reply "
                        "'yes' again to confirm this high-value order."
                    ),
                    high_value_approval_token=approval_token
                )

            # Second approval: verify the signed token
            high_value_approved = (
                _verify_high_value_approval_token(
                    token=payload.high_value_approval_token,
                    user_id=current_user.id,
                    confirmation_id=confirmation_id
                )
            )

        elif payload.high_value_approval_token:

            raise HTTPException(
                status_code=403,
                detail="Unexpected high-value approval token."
            )

        # Release the database read transaction before
        # calling the MCP server.
        db.rollback()

        # ----------------------------------
        # PLACE ORDER THROUGH MCP
        # ----------------------------------

        try:

            order_result = await place_order_via_mcp(
                access_token=access_token.strip(),
                mcp_url=(
                    f"{str(request.base_url).rstrip('/')}/mcp"
                ),
                confirmation_id=confirmation_id,
                high_value_approved=high_value_approved
            )

            if isinstance(order_result, dict):

                order_id = order_result.get(
                    "order_id",
                    "your order"
                )

                order_status = order_result.get(
                    "status",
                    "PLACED"
                )

                order_total = order_result.get(
                    "total_amount",
                    total_amount
                )

                reply = (
                    f"Your order has been placed successfully! "
                    f"Order ID: #{order_id}. "
                    f"Total: ₹{order_total}. "
                    f"Status: {order_status}. "
                    "Thank you for ordering with Twiggy!"
                )

            else:

                reply = (
                    "Your order was placed successfully!"
                )

            return ChatResponse(
                reply=reply,
                tool_calls=[
                    {
                        "name": "place_order",
                        "status": "success"
                    }
                ],
                order_placed=order_result
            )

        except Exception:

            logging.exception(
                "Conversational order placement failed."
            )

            raise HTTPException(
                status_code=502,
                detail=(
                    "Order placement could not be completed. "
                    "Please check your cart and order status."
                )
            )

    # ----------------------------------
    # NORMAL GENIE CONVERSATION
    # ----------------------------------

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

    except HTTPException:

        raise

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
