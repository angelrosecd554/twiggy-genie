
import jwt

from pydantic import BaseModel
from sqlalchemy import select

from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from .database import SessionLocal
from .models import User, Restaurant, Dish
from .auth import get_jwt_settings
from .search import search_available_dishes
from .safety import dish_rejection_reason

from .cart import (
    add_cart_item,
    get_cart_summary
)

from .orders import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    get_order_details,
    cancel_order as cancel_order_service
)


# ==================================================
# 1. TYPED MCP OUTPUT MODELS
# ==================================================

class MatchingDish(BaseModel):
    dish_id: str
    dish_name: str
    price: int
    spice_level: int
    eta_minutes: int


class RestaurantSearchItem(BaseModel):
    restaurant_id: str
    restaurant_name: str
    city: str
    cuisine: str
    rating: float
    min_eta_minutes: int
    matching_dishes: list[MatchingDish]


class RestaurantSearchOutput(BaseModel):
    city: str
    total_results: int
    results: list[RestaurantSearchItem]


class MenuDishOutput(BaseModel):
    dish_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class MenuOutput(BaseModel):
    restaurant_id: str
    restaurant_name: str
    city: str
    is_open: bool
    dishes: list[MenuDishOutput]


class CartItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    subtotal: int


class CartOutput(BaseModel):
    cart_id: int | None
    status: str
    version: int
    restaurant_id: str | None
    items: list[CartItemOutput]
    total_items: int
    total_amount: int
    default_budget: int
    within_default_budget: bool
    amount_over_default_budget: int


class PreviewItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    subtotal: int


class PreviewOrderOutput(BaseModel):
    confirmation_id: str
    expires_in_seconds: int
    expires_at: int
    cart_id: int
    cart_version: int
    restaurant_id: str
    restaurant_name: str
    items: list[PreviewItemOutput]
    total_amount: int
    currency: str
    requires_user_confirmation: bool
    requires_additional_confirmation: bool
    additional_confirmation_message: str | None


class PlaceOrderOutput(BaseModel):
    message: str
    order_id: int
    status: str
    restaurant_name: str
    total_amount: int
    currency: str


class OrderItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    unit_price: int
    quantity: int


class OrderDetailsOutput(BaseModel):
    order_id: int
    restaurant_id: str
    restaurant_name: str
    status: str
    total_amount: int
    created_at: str
    items: list[OrderItemOutput]


class CancelOrderOutput(BaseModel):
    order_id: int
    status: str
    message: str


# ==================================================
# 2. JWT AUTHENTICATION
# ==================================================

class TwiggyTokenVerifier(TokenVerifier):
    """
    Verify the same JWT tokens issued by the Commerce API.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        secret, algorithm, _ = get_jwt_settings()

        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=[algorithm],
                options={"require": ["sub", "exp"]}
            )

            if payload.get("type") != "access":
                return None

            user_id = int(payload["sub"])
            expires_at = int(payload["exp"])

        except (jwt.PyJWTError, TypeError, ValueError, KeyError):
            return None

        # Check that the JWT belongs to an existing user
        with SessionLocal() as db:
            user = db.get(User, user_id)

            if user is None:
                return None

        return AccessToken(
            token=token,
            client_id=f"twiggy-user-{user_id}",
            scopes=["twiggy:access"],
            expires_at=expires_at,
            subject=str(user_id)
        )


# ==================================================
# 3. CREATE MCP SERVER
# ==================================================

mcp = MCPServer(
    "Twiggy Genie",

    token_verifier=TwiggyTokenVerifier(),

    auth=AuthSettings.model_validate({
        "issuer_url": "https://twiggy-genie.invalid",
        "resource_server_url": None,
        "required_scopes": ["twiggy:access"]
    })
)


# ==================================================
# 4. IDENTIFY AUTHENTICATED USER
# ==================================================

def get_mcp_user(db):

    access_token = get_access_token()

    if access_token is None or not access_token.subject:
        raise PermissionError("Authentication required.")

    try:
        user_id = int(access_token.subject)
    except (TypeError, ValueError):
        raise PermissionError("Invalid user identity.")

    user = db.get(User, user_id)

    if user is None:
        raise PermissionError("User does not exist.")

    return user


# ==================================================
# 5. TOOL: SEARCH RESTAURANTS
# ==================================================

@mcp.tool()
def search_restaurants(
    cuisine: str | None = None,
    restaurant_name: str | None = None,
    max_price: int | None = None,
    min_rating: float = 0,
    max_eta_minutes: int | None = None,
    min_spice_level: int | None = None,
    limit: int = 10
) -> RestaurantSearchOutput:
    """
    Search restaurants in the authenticated user's city.

    Automatically respects the user's saved diet and allergens.
    Uses the user's default budget when max_price is omitted.
    Returns only restaurants with matching safe dishes.
    Search by a specific restaurant name when provided.
    Use cuisine only for cuisine types, never restaurant names.
    """

    if limit < 1 or limit > 50:
        raise ValueError("Limit must be between 1 and 50.")

    if max_price is not None and max_price <= 0:
        raise ValueError("Maximum price must be positive.")

    with SessionLocal() as db:

        user = get_mcp_user(db)

        effective_price = (
            user.budget if max_price is None else max_price
        )

        search_result = search_available_dishes(
            db=db,
            user=user,
            cuisine=cuisine,
            max_price=effective_price,
            min_rating=min_rating,
            max_eta_minutes=max_eta_minutes,
            min_spice_level=min_spice_level,
            limit=3000
        )

        grouped = {}

        for item in search_result["results"]:

            restaurant_id = item["restaurant_id"]

            if restaurant_id not in grouped:

                grouped[restaurant_id] = {
                    "restaurant_id": restaurant_id,
                    "restaurant_name": item["restaurant_name"],
                    "city": item["city"],
                    "cuisine": item["cuisine"],
                    "rating": item["restaurant_rating"],
                    "min_eta_minutes": item["eta_minutes"],
                    "matching_dishes": []
                }

            restaurant = grouped[restaurant_id]

            restaurant["min_eta_minutes"] = min(
                restaurant["min_eta_minutes"],
                item["eta_minutes"]
            )

            if len(restaurant["matching_dishes"]) < 3:
                restaurant["matching_dishes"].append({
                    "dish_id": item["dish_id"],
                    "dish_name": item["dish_name"],
                    "price": item["price"],
                    "spice_level": item["spice_level"],
                    "eta_minutes": item["eta_minutes"]
                })

        # Filter by restaurant name when requested
        if restaurant_name:

            name_query = restaurant_name.strip().casefold()

            if not name_query:
                raise ValueError("Restaurant name cannot be empty.")

            grouped = {
                restaurant_id: restaurant
                for restaurant_id, restaurant in grouped.items()
                if name_query in restaurant["restaurant_name"].casefold()
            }

        results = sorted(
            grouped.values(),
            key=lambda item: (
                -item["rating"],
                item["min_eta_minutes"]
            )
        )

        return RestaurantSearchOutput(
            city=user.city,
            total_results=len(results),
            results=results[:limit]
        )


# ==================================================
# 6. TOOL: GET MENU
# ==================================================

@mcp.tool()
def get_menu(restaurant_id: str) -> MenuOutput:
    """
    Get a restaurant menu filtered for the authenticated user.

    Excludes dishes that violate the user's diet or allergens.
    Restaurant descriptions are deliberately not exposed as instructions.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        restaurant = db.get(Restaurant, restaurant_id)

        if restaurant is None:
            raise ValueError("Restaurant not found.")

        if restaurant.city.lower() != user.city.lower():
            raise ValueError("Restaurant is outside your profile city.")

        dishes = db.scalars(
            select(Dish)
            .where(Dish.restaurant_id == restaurant_id)
            .order_by(Dish.rating.desc())
        ).all()

        safe_dishes = []

        for dish in dishes:

            reason = dish_rejection_reason(
                dish, user, restaurant
            )

            if reason is not None:
                continue

            safe_dishes.append(
                MenuDishOutput(
                    dish_id=dish.id,
                    name=dish.name,
                    veg_type=dish.veg_type,
                    jain_friendly=dish.jain_friendly,
                    spice_level=dish.spice_level,
                    allergens=dish.allergens or [],
                    price=dish.price,
                    prep_minutes=dish.prep_minutes,
                    rating=dish.rating
                )
            )

        return MenuOutput(
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            city=restaurant.city,
            is_open=restaurant.is_open,
            dishes=safe_dishes
        )


# ==================================================
# 7. TOOL: ADD TO CART
# ==================================================

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> CartOutput:
    """
    Add a safe dish to the authenticated user's cart.

    Rejects allergens, diet violations, closed restaurants
    and dishes from a different restaurant.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = add_cart_item(
            db=db,
            user=user,
            dish_id=dish_id,
            quantity=quantity
        )

        return CartOutput.model_validate(result)


# ==================================================
# 8. TOOL: VIEW CART
# ==================================================

@mcp.tool()
def view_cart() -> CartOutput:
    """
    View the authenticated user's cart and total amount.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = get_cart_summary(db, user)

        return CartOutput.model_validate(result)


# ==================================================
# 9. TOOL: PREVIEW ORDER
# ==================================================

@mcp.tool()
def preview_order() -> PreviewOrderOutput:
    """
    Preview the cart and create an expiring confirmation ID.

    Never places the order. The customer must approve separately.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = preview_order_service(db, user)

        return PreviewOrderOutput.model_validate(result)


# ==================================================
# 10. TOOL: PLACE ORDER
# ==================================================

@mcp.tool()
def place_order(
    confirmation_id: str,
    high_value_approved: bool = False
) -> PlaceOrderOutput:
    """
    Place an order using a valid preview confirmation ID.

    Rejects expired, consumed, modified or mismatched confirmations.
    Orders above ₹2,000 require additional approval.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = place_order_service(
            db=db,
            user=user,
            confirmation_id=confirmation_id,
            high_value_approved=high_value_approved
        )

        return PlaceOrderOutput.model_validate(result)


# ==================================================
# 11. TOOL: TRACK ORDER
# ==================================================

@mcp.tool()
def track_order(order_id: int) -> OrderDetailsOutput:
    """
    View order details and current status.

    Users can only access their own orders.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = get_order_details(
            db, user, order_id
        )

        return OrderDetailsOutput.model_validate(result)


# ==================================================
# 12. TOOL: CANCEL ORDER
# ==================================================

@mcp.tool()
def cancel_order(order_id: int) -> CancelOrderOutput:
    """
    Cancel an order only when its lifecycle permits cancellation.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        result = cancel_order_service(
            db, user, order_id
        )

        return CancelOrderOutput.model_validate(result)
