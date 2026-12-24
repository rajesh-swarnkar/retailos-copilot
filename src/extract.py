import os
import sys
from google import genai
from pydantic import BaseModel
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv(override=True)
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-3.8-flash"

class KYC(BaseModel):
    full_name: str
    date_of_birth: str   # YYYY-MM-DD
    id_number: str
    address: str

def read_pdf(path: str) -> str:
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    if not text.strip():
        raise ValueError(f"No text found in {path}. It may be a scanned image PDF.")
    return text

def extract_kyc(text: str):
    resp = client.models.generate_content(
        model=MODEL,
        contents=f"Extract the KYC fields. Date as YYYY-MM-DD.\n\n{text}",
        config={"response_mime_type": "application/json", "response_schema": KYC},
    )
    return resp.parsed, resp.usage_metadata

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/kyc_form.pdf"
    text = read_pdf(path)
    print(f"Read {len(text)} characters from {path}")

    data, usage = extract_kyc(text)
    print(data)
    print("tokens in/out:", usage.prompt_token_count, usage.candidates_token_count)