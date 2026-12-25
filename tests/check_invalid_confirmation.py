import asyncio
import getpass

import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client


MCP_URL = "http://127.0.0.1:8000/mcp"


async def main():

    token = getpass.getpass(
        "Enter fresh test JWT (hidden): "
    ).strip()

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

            print("\nTesting invalid confirmation ID...")

            result = await client.call_tool(
                "place_order",
                {
                    "confirmation_id": (
                        "00000000-0000-0000-0000-000000000000"
                    ),
                    "high_value_approved": False
                }
            )

            if result.is_error:

                print(
                    "\nPASS: Invalid confirmation ID was rejected."
                )

                print("Error response:", result.content)

            else:

                raise RuntimeError(
                    "FAIL: Order placement succeeded "
                    "with an invalid confirmation ID!"
                )


if __name__ == "__main__":
    asyncio.run(main())