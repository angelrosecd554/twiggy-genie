
# Central food-safety validation for Twiggy Genie


def dish_rejection_reason(dish, user, restaurant):
    """
    Return a rejection reason if a dish is unsafe
    for the given user.

    Return None if the dish is allowed.
    """

    # 1. Check whether the restaurant exists
    if restaurant is None:
        return "Restaurant does not exist."

    # 2. Closed restaurants cannot accept orders
    if not restaurant.is_open:
        return "Restaurant is currently closed."

    # 3. Verify that the dish belongs to this restaurant
    if dish.restaurant_id != restaurant.id:
        return "Dish belongs to a different restaurant."

    # 4. Check dietary restrictions
    diet = (user.diet or "").strip().lower()
    veg_type = (dish.veg_type or "").strip().lower()

    allowed_types = {
        "veg": {"veg"},
        "jain": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"}
    }

    if diet not in allowed_types:
        return "Unknown dietary preference."

    if veg_type not in allowed_types[diet]:
        return "Dish violates the user's dietary preference."

    # Jain food must also be explicitly marked Jain-friendly
    if diet == "jain" and not dish.jain_friendly:
        return "Dish is not marked as Jain-friendly."

    # 5. Check allergens
    user_allergens = {
        str(item).strip().lower()
        for item in (user.allergens or [])
    }

    dish_allergens = {
        str(item).strip().lower()
        for item in (dish.allergens or [])
    }

    matching_allergens = user_allergens.intersection(
        dish_allergens
    )

    if matching_allergens:
        names = ", ".join(sorted(matching_allergens))
        return f"Dish contains declared allergen(s): {names}."

    # All checks passed
    return None
