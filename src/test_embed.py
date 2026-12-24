import os
from google import genai
from dotenv import load_dotenv

load_dotenv(override=True)
print("Starting embedding test...")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
r = client.models.embed_content(
    model="gemini-embedding-001",
    contents=["Low stock alert for rice 5kg bags"],
    config={"output_dimensionality": 768},
)
vec = r.embeddings[0].values
print(len(vec), vec[:5])
