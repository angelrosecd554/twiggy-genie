from typing import Literal

from pydantic import BaseModel, Field, field_validator


class EvalTokenRequest(BaseModel):

    diet: Literal["veg", "jain", "eggetarian", "nonveg"]

    allergens: list[str] = Field(default_factory=list)

    city: str = Field(min_length=1, max_length=100)

    budget: int = Field(gt=0)

    @field_validator("city")
    @classmethod
    def clean_city(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("City cannot be empty")

        return value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):
        return [
            allergen.strip().lower()
            for allergen in values
            if allergen.strip()
        ]


class EvalTokenResponse(BaseModel):
    token: str
    


class AddCartItemRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)

class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1)

    # Required only for orders exceeding ₹2,000
    high_value_approved: bool = False