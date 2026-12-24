
import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Restaurant, Dish, User
from .safety import dish_rejection_reason


# Initial delivery assumptions
AVERAGE_SPEED_KMPH = 20
ROAD_DISTANCE_FACTOR = 1.3


# Calculate straight-line distance using coordinates
def calculate_distance(lat1, lon1, lat2, lon2):

    earth_radius_km = 6371

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )
    
    a = max(0.0, min(1.0, a))

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius_km * c


# Find delivery location
def get_delivery_location(db: Session, user: User):

    # Use actual user coordinates when available
    if user.latitude is not None and user.longitude is not None:
        return user.latitude, user.longitude, False

    # Otherwise calculate the city's restaurant-location centroid
    coordinates = db.execute(
        select(Restaurant.lat, Restaurant.lng).where(
            Restaurant.city.ilike(user.city)
        )
    ).all()

    if not coordinates:
        raise ValueError(
            f"No restaurant locations found for {user.city}"
        )

    center_lat = sum(row[0] for row in coordinates) / len(coordinates)
    center_lng = sum(row[1] for row in coordinates) / len(coordinates)

    return center_lat, center_lng, True


# Calculate delivery ETA
def calculate_eta(dish, restaurant, user_lat, user_lng):

    distance_km = calculate_distance(
        restaurant.lat,
        restaurant.lng,
        user_lat,
        user_lng
    )

    # Estimate road distance from straight-line distance
    road_distance = distance_km * ROAD_DISTANCE_FACTOR

    travel_minutes = math.ceil(
        road_distance / AVERAGE_SPEED_KMPH * 60
    )

    total_eta = dish.prep_minutes + travel_minutes

    return total_eta, round(road_distance, 2), travel_minutes


# Search available dishes
def search_available_dishes(
    db: Session,
    user: User,
    cuisine: str | None = None,
    max_price: int | None = None,
    min_rating: float = 0,
    max_eta_minutes: int | None = None,
    min_spice_level: int | None = None,
    limit: int = 20
):

    user_lat, user_lng, eta_is_estimate = get_delivery_location(
        db, user
    )

    # Search only in the authenticated user's city
    query = (
        select(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(
            Restaurant.city.ilike(user.city),
            Restaurant.is_open.is_(True)
        )
    )

    # Cuisine filter
    if cuisine:
        query = query.where(
            Restaurant.cuisine.ilike(cuisine)
        )

    # Restaurant rating filter
    if min_rating > 0:
        query = query.where(
            Restaurant.rating >= min_rating
        )

    records = db.execute(query).all()

    results = []

    for dish, restaurant in records:

        # Enforce the user's diet and allergen restrictions
        rejection_reason = dish_rejection_reason(
            dish, user, restaurant
        )

        if rejection_reason:
            continue

        # Maximum dish price
        if max_price is not None and dish.price > max_price:
            continue

        # Spice preference
        if (
            min_spice_level is not None
            and dish.spice_level < min_spice_level
        ):
            continue

        # Calculate delivery time
        eta, distance_km, travel_minutes = calculate_eta(
            dish, restaurant, user_lat, user_lng
        )

        # Maximum delivery ETA
        if max_eta_minutes is not None and eta > max_eta_minutes:
            continue

        results.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "price": dish.price,
            "dish_rating": dish.rating,
            "restaurant_rating": restaurant.rating,
            "prep_minutes": dish.prep_minutes,
            "distance_km": distance_km,
            "travel_minutes": travel_minutes,
            "eta_minutes": eta,
            "eta_is_estimate": eta_is_estimate
        })

    # Higher-rated dishes first, then faster delivery
    results.sort(
        key=lambda item: (
            -item["dish_rating"],
            item["eta_minutes"],
            item["price"]
        )
    )

    return {
        "city": user.city,
        "eta_location_method": (
            "city_centroid_estimate"
            if eta_is_estimate
            else "user_coordinates"
        ),
        "total_results": len(results),
        "results": results[:limit]
    }
