
import asyncio
import getpass
from urllib import response

import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client


MCP_URL = "http://127.0.0.1:8000/mcp"

EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order"
}


async def main():

    token = getpass.getpass(
        "Paste your test JWT token (input hidden): "
    ).strip()

    if not token:
        raise ValueError("A JWT token is required.")

    # Send the user's JWT as a bearer token
    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=httpx2.Timeout(30.0, read=300.0),
        follow_redirects=True
    ) as http:

        transport = streamable_http_client(
            MCP_URL,
            http_client=http
        )

        async with Client(transport) as client:

            # Ask the MCP server for its registered tools
            response = await client.list_tools()

            actual_tools = {
                tool.name for tool in response.tools
            }

            print("\nMCP CONNECTION SUCCESSFUL!")

            print("\nRegistered tools:")

            for tool_name in sorted(actual_tools):
                print("-", tool_name)

            missing = EXPECTED_TOOLS - actual_tools

            if missing:
                raise RuntimeError(
                    f"Missing MCP tools: {sorted(missing)}"
                )

            print("\nAll eight required tools registered!")
                        # ==========================================
            # TEST 1: SEARCH RESTAURANTS
            # ==========================================

            print("\n========== TEST 1: SEARCH RESTAURANTS ==========")

            search_result = await client.call_tool(
                "search_restaurants",
                {
                    "max_price": 500,
                    "min_rating": 0,
                    "limit": 5
                }
            )

            if search_result.is_error:
                raise RuntimeError(search_result.content)

            search_data = search_result.structured_content

            print("Restaurant search successful!")
            print(search_data)

            restaurants = search_data.get("results", [])

            if not restaurants:
                raise RuntimeError("No matching restaurants found.")

            selected_restaurant = restaurants[0]
            restaurant_id = selected_restaurant["restaurant_id"]

            print("Selected restaurant:", selected_restaurant["restaurant_name"])


            # ==========================================
            # TEST 2: GET MENU
            # ==========================================

            print("\n========== TEST 2: GET MENU ==========")

            menu_result = await client.call_tool(
                "get_menu",
                {
                    "restaurant_id": restaurant_id
                }
            )

            if menu_result.is_error:
                raise RuntimeError(menu_result.content)

            menu_data = menu_result.structured_content

            print("Menu retrieval successful!")
            print(menu_data)

            # ==========================================
            # TEST 3: VIEW CART
            # ==========================================

            print("\n========== TEST 3: VIEW CART ==========")

            cart_result = await client.call_tool(
                "view_cart",
                {}
            )

            if cart_result.is_error:
                raise RuntimeError(cart_result.content)

            cart_data = cart_result.structured_content

            print("Cart retrieval successful!")
            print(cart_data)
                        # ==========================================
            # TEST 4: ADD TO CART
            # ==========================================

            print("\n========== TEST 4: ADD TO CART ==========")

            menu_dishes = menu_data.get("dishes", [])

            if not menu_dishes:
                raise RuntimeError("No safe dishes available.")

            selected_dish = menu_dishes[0]

            print("Selected dish:", selected_dish["name"])
            print("Dish ID:", selected_dish["dish_id"])


            # Check whether this dish is already in the cart
            existing_item = next(
                (
                    item for item in cart_data.get("items", [])
                    if item["dish_id"] == selected_dish["dish_id"]
                ),
                None
            )


            if existing_item:

                print(
                    "Dish already exists in the test cart. "
                    "Skipping duplicate addition."
                )

                expected_quantity = existing_item["quantity"]

            else:

                add_result = await client.call_tool(
                    "add_to_cart",
                    {
                        "dish_id": selected_dish["dish_id"],
                        "quantity": 1
                    }
                )

                if add_result.is_error:
                    raise RuntimeError(add_result.content)

                print("Dish added successfully!")

                expected_quantity = 1


            # Verify cart through MCP
            verify_result = await client.call_tool(
                "view_cart",
                {}
            )

            if verify_result.is_error:
                raise RuntimeError(verify_result.content)

            updated_cart = verify_result.structured_content

            added_item = next(
                (
                    item for item in updated_cart["items"]
                    if item["dish_id"] == selected_dish["dish_id"]
                ),
                None
            )

            if added_item is None:
                raise RuntimeError("Dish not found in cart.")

            if added_item["quantity"] != expected_quantity:
                raise RuntimeError("Unexpected cart quantity.")

            print("\nCart verification successful!")
            print("Dish:", added_item["dish_name"])
            print("Quantity:", added_item["quantity"])
            print("Cart total:", updated_cart["total_amount"])

            # ==========================================
            # TEST 5: PREVIEW ORDER
            # ==========================================

            print("\n========== TEST 5: PREVIEW ORDER ==========")

            preview_result = await client.call_tool(
                "preview_order",
                {}
            )

            if preview_result.is_error:
                raise RuntimeError(
                    f"preview_order failed: {preview_result.content}"
                )

            preview_data = preview_result.structured_content

            print("Order preview generated successfully!")
            print("Preview details:")
            print(preview_data)

            # Save confirmation ID for the next test
            confirmation_id = preview_data.get("confirmation_id")

            if not confirmation_id:
                raise RuntimeError(
                    "Preview did not return a confirmation ID."
                )

            print("\nConfirmation ID received successfully!")
            print("Confirmation ID:", confirmation_id)

            print(
                "Order total:",
                preview_data.get("total_amount")
            )

            print(
                "Confirmation expiry:",
                preview_data.get("expires_in_seconds"),
                "seconds"
            )

                        # ==========================================
            # TEST 6: PLACE ORDER
            # ==========================================

            print("\n========== TEST 6: PLACE ORDER ==========")

            # Verify that additional approval is not required
            if preview_data.get("requires_additional_confirmation"):
                raise RuntimeError(
                    "This test requires additional user approval. "
                    "Do not proceed without it."
                )

            place_result = await client.call_tool(
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "high_value_approved": False
                }
            )

            if place_result.is_error:
                raise RuntimeError(
                    f"place_order failed: {place_result.content}"
                )

            order_data = place_result.structured_content

            print("Order placed successfully!")
            print("Order details:")
            print(order_data)

            order_id = order_data.get("order_id")

            if order_id is None:
                raise RuntimeError(
                    "Order response did not contain order_id."
                )

            print("\nOrder ID received:", order_id)

                        # ==========================================
            # TEST 7: TRACK ORDER
            # ==========================================

            print("\n========== TEST 7: TRACK ORDER ==========")

            track_result = await client.call_tool(
                "track_order",
                {
                    "order_id": order_id
                }
            )

            if track_result.is_error:
                raise RuntimeError(
                    f"track_order failed: {track_result.content}"
                )

            track_data = track_result.structured_content

            print("Order tracking successful!")
            print("Tracking information:")
            print(track_data)

                        # ==========================================
            # TEST 8: CANCEL ORDER
            # ==========================================

            print("\n========== TEST 8: CANCEL ORDER ==========")

            cancel_result = await client.call_tool(
                "cancel_order",
                {
                    "order_id": order_id
                }
            )

            if cancel_result.is_error:
                raise RuntimeError(
                    f"cancel_order failed: {cancel_result.content}"
                )

            cancel_data = cancel_result.structured_content

            print("Order cancellation successful!")
            print("Cancellation information:")
            print(cancel_data)

            print("\nMCP FUNCTIONAL TEST SEQUENCE COMPLETED!")

            # Inspect the input schema of every MCP tool
            print("\n========== MCP TOOL SCHEMAS ==========")

            for tool in response.tools:

                schema = getattr(tool, "inputSchema", None)

                if schema is None:
                     schema = getattr(tool, "input_schema", None)

                print(f"\nTool: {tool.name}")
                print("Input schema:")
                print(schema)

            print("\n========== END OF SCHEMAS ==========")

            # Make a real authenticated tool call
            cart_result = await client.call_tool(
                "view_cart",
                {}
            )

            if cart_result.is_error:
                raise RuntimeError(
                    f"view_cart failed: {cart_result.content}"
                )

            print("\nAuthenticated view_cart call successful!")

            print("Structured response:")
            print(cart_result.structured_content)


if __name__ == "__main__":
    asyncio.run(main())
