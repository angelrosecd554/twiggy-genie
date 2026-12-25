import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# Load the project's .env file
PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


# Read the API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env!")


# Create Gemini client
client = genai.Client(api_key=api_key)


# Send a test request
try:

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Reply with exactly: Twiggy Genie connection successful!"
    )

    print("\nGemini API connection successful!")
    print("Gemini response:", response.text)

except Exception as error:

    print("\nGemini API connection failed.")
    print("Error:", type(error).__name__)
    print("Details:", error)