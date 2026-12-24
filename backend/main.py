
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from .database import get_db
from .models import Restaurant, Dish

from uuid import uuid4

from .models import User
from .schemas import EvalTokenRequest, EvalTokenResponse
from .auth import create_access_token, get_current_user

# Create the FastAPI application
app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="Backend API for Twiggy food delivery platform",
    version="1.0.0"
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