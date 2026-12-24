import os
from google import genai
from dotenv import load_dotenv

load_dotenv(override=True)
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

for m in client.models.list():
    actions = getattr(m, "supported_actions", None) or []
    if "generateContent" in actions or "embedContent" in actions:
        print(m.name, "->", ", ".join(actions))