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

# ----------------------------------
# USER SIGNUP
# ----------------------------------

class SignupRequest(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: str = Field(
        min_length=5,
        max_length=255
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )

    address: str = Field(
        min_length=1,
        max_length=500
    )

    city: str = Field(
        min_length=1,
        max_length=100
    )

    diet: Literal["veg", "jain", "eggetarian", "nonveg"]

    allergens: list[str] = Field(default_factory=list)

    budget: int = Field(
        default=500,
        gt=0
    )

    @field_validator("name", "address", "city")
    @classmethod
    def clean_text_fields(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):

        value = value.strip().lower()

        if (
            "@" not in value
            or "." not in value.rsplit("@", 1)[-1]
        ):
            raise ValueError("Enter a valid email address.")

        return value

    @field_validator("allergens")
    @classmethod
    def clean_allergens(cls, values):

        return [
            allergen.strip().lower()
            for allergen in values
            if allergen.strip()
        ]


# ----------------------------------
# USER LOGIN
# ----------------------------------

class LoginRequest(BaseModel):

    email: str = Field(
        min_length=5,
        max_length=255
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):

        value = value.strip().lower()

        if (
            "@" not in value
            or "." not in value.rsplit("@", 1)[-1]
        ):
            raise ValueError("Enter a valid email address.")

        return value


# ----------------------------------
# AUTHENTICATION RESPONSE
# ----------------------------------

class AuthResponse(BaseModel):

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


# ----------------------------------
# GEMINI CHAT SCHEMAS
# ----------------------------------

class ChatMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        min_length=1,
        max_length=4000
    )


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=2000
    )

    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=12
    )

    confirmation_id: str | None = None

    high_value_approval_token: str | None = None

    @field_validator("message")
    @classmethod
    def clean_message(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value


class ChatToolActivity(BaseModel):

    name: str

    status: Literal["success", "error", "blocked"]


class ChatResponse(BaseModel):

    reply: str

    tool_calls: list[ChatToolActivity] = Field(
        default_factory=list
    )

    recommendations: list[dict] = Field(
        default_factory=list
    )

    order_preview: dict | None = None

    high_value_approval_token: str | None = None

    order_placed: dict | None = None

    approval_cancelled: bool = False

    gemini_usage: dict | None = None