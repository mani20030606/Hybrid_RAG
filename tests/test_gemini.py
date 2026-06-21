import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("Testing Gemini connection...")

try:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Say hello in one word."
    )
    print("Gemini works! Response:", response.text.strip())
except Exception as e:
    print("Gemini error:", type(e).__name__, str(e))