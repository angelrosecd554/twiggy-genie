
import json
from pathlib import Path

from .database import SessionLocal
from .models import Restaurant, Dish


# Locate the dataset directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_ROOT / "data"


# Read JSON files
def load_json(filename):
    file_path = DATA_FOLDER / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():

    restaurants_data = load_json("restaurants.json")
    dishes_data = load_json("dishes.json")

    # Validate the dataset structure
    if not isinstance(restaurants_data, list):
        raise ValueError("Restaurants data must be a list.")

    if not isinstance(dishes_data, list):
        raise ValueError("Dishes data must be a list.")

    # Check restaurant references before importing
    restaurant_ids = {r["id"] for r in restaurants_data}

    invalid_dishes = [
        dish for dish in dishes_data
        if dish["restaurant_id"] not in restaurant_ids
    ]

    if invalid_dishes:
        raise ValueError(
            f"Found {len(invalid_dishes)} dishes with invalid restaurant IDs."
        )

    db = SessionLocal()

    try:
        # Import restaurants first
        for restaurant in restaurants_data:
            db.merge(Restaurant(**restaurant))

        # Ensure restaurants are processed before dishes
        db.flush()

        # Import dishes
        for dish in dishes_data:
            db.merge(Dish(**dish))

        # Save everything
        db.commit()

        print("DATABASE SEEDING SUCCESSFUL!")
        print("Restaurants imported:", len(restaurants_data))
        print("Dishes imported:", len(dishes_data))

        print("\nVerifying database records:")

        print("Restaurant records:", db.query(Restaurant).count())
        print("Dish records:", db.query(Dish).count())

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
