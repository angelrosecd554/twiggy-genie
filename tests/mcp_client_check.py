
import asyncio
import getpass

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
