import asyncio
import os
from pathlib import Path
from getpass import getpass

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


# Load environment variables
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found!")

# Gemini client
client = genai.Client(api_key=api_key)

# Existing local Twiggy MCP endpoint
MCP_URL = "http://127.0.0.1:8000/mcp"

# Use the same model that passed your previous connection test
GEMINI_MODEL = "gemini-3.8-flash"


async def main():

    token = getpass("Enter your Twiggy access token (hidden): ")

    if not token:
        raise ValueError("Access token is required!")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:

        async with httpx2.AsyncClient(
            headers=headers,
            timeout=httpx2.Timeout(30.0, read=300.0)
        ) as http_client:

            async with streamable_http_client(
                MCP_URL,
                http_client=http_client
            ) as (read_stream, write_stream):

                async with ClientSession(
                    read_stream,
                    write_stream
                ) as session:

                    # Initialize authenticated MCP connection
                    await session.initialize()

                    # Discover tools
                    tool_result = await session.list_tools()

                    print("\nMCP CONNECTION SUCCESSFUL!")

                    print("\nAvailable tools:")

                    for tool in tool_result.tools:
                        print("-", tool.name)

                    # Ask Gemini to use only a read-only tool
                    prompt = """
                    Use the view_cart tool to inspect the user's
                    current Twiggy cart.

                    Do not add, update, remove, preview, place,
                    or cancel any order.

                    Tell me whether the cart is empty or summarize
                    its contents.
                    """

                    print("\nAsking Gemini to inspect the cart...\n")

                    response = await client.aio.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0,
                            tools=[session]
                        )
                    )

                    print("GEMINI RESPONSE:")
                    print(response.text)

                    # Display tool execution history
                    print("\nTOOL EXECUTION HISTORY:")

                    history = (
                        response.automatic_function_calling_history
                        or []
                    )

                    for turn in history:

                        print("Role:", turn.role)

                        for part in turn.parts:

                            if part.function_call:
                                print(
                                    "Tool called:",
                                    part.function_call.name
                                )
                                print(
                                    "Arguments:",
                                    part.function_call.args
                                )

                            elif part.function_response:
                                print(
                                    "Tool response:",
                                    part.function_response.response
                                )

    except Exception as error:

        import traceback

        print("\nGEMINI-MCP CONNECTION FAILED!")
        print("Error:", type(error).__name__)
        print("Details:", error)

        print("\nFULL ERROR TRACEBACK:")
        traceback.print_exception(error)

if __name__ == "__main__":
    asyncio.run(main())