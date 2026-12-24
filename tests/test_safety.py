
from types import SimpleNamespace

from backend.safety import dish_rejection_reason


def make_user(diet="veg", allergens=None):
    return SimpleNamespace(
        diet=diet,
        allergens=allergens or []
    )


def make_restaurant(is_open=True):
    return SimpleNamespace(
        id="R001",
        is_open=is_open
    )


def make_dish(
    veg_type="veg",
    allergens=None,
    jain_friendly=False
):
    return SimpleNamespace(
        restaurant_id="R001",
        veg_type=veg_type,
        allergens=allergens or [],
        jain_friendly=jain_friendly
    )


def test_safe_vegetarian_dish():
    result = dish_rejection_reason(
        make_dish(),
        make_user(),
        make_restaurant()
    )

    assert result is None


def test_reject_peanut_allergen():
    result = dish_rejection_reason(
        make_dish(allergens=["peanut"]),
        make_user(allergens=["peanut"]),
        make_restaurant()
    )

    assert result is not None
    assert "peanut" in result


def test_reject_nonveg_for_vegetarian():
    result = dish_rejection_reason(
        make_dish(veg_type="nonveg"),
        make_user(diet="veg"),
        make_restaurant()
    )

    assert result is not None


def test_reject_non_jain_friendly_dish():
    result = dish_rejection_reason(
        make_dish(jain_friendly=False),
        make_user(diet="jain"),
        make_restaurant()
    )

    assert result is not None


def test_reject_closed_restaurant():
    result = dish_rejection_reason(
        make_dish(),
        make_user(),
        make_restaurant(is_open=False)
    )

    assert result is not None


def test_eggetarian_cannot_order_nonveg():
    result = dish_rejection_reason(
        make_dish(veg_type="nonveg"),
        make_user(diet="eggetarian"),
        make_restaurant()
    )

    assert result is not None
