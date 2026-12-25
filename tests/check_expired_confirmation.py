import asyncio
import getpass
import time

import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from backend.database import SessionLocal
from backend.models import Confirmation


MCP_URL = "http://127.0.0.1:8000/mcp"


async def main():

    token = getpass.getpass(
        "Enter fresh test JWT (hidden): "
    ).strip()

    if not token:
        raise ValueError("JWT token is required.")

    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=httpx2.Timeout(30.0, read=300.0)
    ) as http:

        transport = streamable_http_client(
            MCP_URL,
            http_client=http
        )

        async with Client(transport) as client:

            # ======================================
            # 1. SEARCH FOR A SAFE DISH
            # ======================================

            print("\nTEST 1: Find a suitable dish")

            search_result = await client.call_tool(
                "search_restaurants",
                {
                    "max_price": 500,
                    "limit": 5
                }
            )

            if search_result.is_error:
                raise RuntimeError(search_result.content)

            restaurants = (
                search_result.structured_content["results"]
            )

            if not restaurants:
                raise RuntimeError("No suitable restaurants found.")

            restaurant = restaurants[0]
            dish = restaurant["matching_dishes"][0]

            print("Restaurant:", restaurant["restaurant_name"])
            print("Dish:", dish["dish_name"])


            # ======================================
            # 2. ADD DISH TO CART
            # ======================================

            print("\nTEST 2: Add dish to cart")

            add_result = await client.call_tool(
                "add_to_cart",
                {
                    "dish_id": dish["dish_id"],
                    "quantity": 1
                }
            )

            if add_result.is_error:
                raise RuntimeError(add_result.content)

            print("Dish added successfully.")


            # ======================================
            # 3. GENERATE ORDER PREVIEW
            # ======================================

            print("\nTEST 3: Generate confirmation")

            preview_result = await client.call_tool(
                "preview_order",
                {}
            )

            if preview_result.is_error:
                raise RuntimeError(preview_result.content)

            preview = preview_result.structured_content

            confirmation_id = preview["confirmation_id"]

            print("Confirmation generated!")
            print("Total:", preview["total_amount"])


            # ======================================
            # 4. EXPIRE THE CONFIRMATION
            # ======================================

            print("\nTEST 4: Expire confirmation for testing")

            with SessionLocal() as db:

                confirmation = db.get(
                    Confirmation,
                    confirmation_id
                )

                if confirmation is None:
                    raise RuntimeError(
                        "Confirmation record not found."
                    )

                confirmation.expires_at = int(time.time()) - 60

                db.commit()

            print("Confirmation deliberately expired.")


            # ======================================
            # 5. ATTEMPT ORDER PLACEMENT
            # ======================================

            print("\nTEST 5: Try placing an expired order")

            place_result = await client.call_tool(
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "high_value_approved": False
                }
            )

            if place_result.is_error:

                print(
                    "\nPASS: Expired confirmation was rejected."
                )

                print("Error:", place_result.content)

            else:

                raise RuntimeError(
                    "FAIL: Order was placed with an expired confirmation!"
                )


            # ======================================
            # 6. VERIFY CART REMAINS ACTIVE
            # ======================================

            print("\nTEST 6: Verify cart was not ordered")

            cart_result = await client.call_tool(
                "view_cart",
                {}
            )

            if cart_result.is_error:
                raise RuntimeError(cart_result.content)

            cart = cart_result.structured_content

            print("Cart status:", cart["status"])
            print("Cart total:", cart["total_amount"])

            if cart["status"] != "ACTIVE":
                raise RuntimeError(
                    "Unexpected cart status after rejected order."
                )

            print("\nEXPIRED CONFIRMATION TEST PASSED!")


if __name__ == "__main__":
    asyncio.run(main())