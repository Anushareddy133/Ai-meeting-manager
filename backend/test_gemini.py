
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")


url = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/gemini-3.5-flash-lite:generateContent"
   )


headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": API_KEY
}

data = {
    "contents": [{
        "parts": [{
            "text": "Explain AI Meeting Manager in two sentences."
        }]
    }]
}

response = requests.post(
    url,
    headers=headers,
    json=data,
    timeout=60
)

print("Status:", response.status_code)


if response.status_code != 200:
    print("Gemini API Error:", response.text)
    exit()

result = response.json()




print(
    result["candidates"][0]["content"]["parts"][0]["text"]
)
