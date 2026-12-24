import os
import sys
import time
from google import genai
from google.genai import errors
from pydantic import BaseModel
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv(override=True)
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-3.8-flash"

# Paid-tier prices in USD per 1M tokens, from ai.google.dev/pricing
PRICE_IN_PER_M = 0.00    # <- put the input price here
PRICE_OUT_PER_M = 0.00   # <- put the output price here
USD_TO_INR = 85          # update to today's rate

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

def extract_kyc(text: str, max_attempts: int = 3):
    for attempt in range(1, max_attempts + 1):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=("Extract the KYC fields. Input dates are DD/MM/YYYY (India). "
                          f"Output date as YYYY-MM-DD.\n\n{text}"),
                config={"response_mime_type": "application/json", "response_schema": KYC},
            )
            if resp.parsed is None:
                raise ValueError(f"Could not parse reply: {resp.text}")
            return resp.parsed, resp.usage_metadata

        except errors.APIError as e:
            # 429 = rate limit, 500/503 = temporary server problem -> retry
            if e.code in (429, 500, 503) and attempt < max_attempts:
                wait = 5 * attempt
                print(f"Attempt {attempt} failed ({e.code}). Retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
        except ValueError as e:
            if attempt < max_attempts:
                print(f"Attempt {attempt}: bad output, retrying... ({e})")
            else:
                raise

def cost_usd(usage) -> float:
    return (usage.prompt_token_count * PRICE_IN_PER_M
            + usage.candidates_token_count * PRICE_OUT_PER_M) / 1_000_000

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/kyc_form.pdf"
    text = read_pdf(path)
    print(f"Read {len(text)} characters from {path}")

    start = time.time()
    data, usage = extract_kyc(text)
    seconds = time.time() - start

    print(data)
    c = cost_usd(usage)
    print(f"tokens in/out: {usage.prompt_token_count} / {usage.candidates_token_count}")
    print(f"latency: {seconds:.2f}s")
    print(f"cost per document: ${c:.6f}  (~₹{c * USD_TO_INR:.4f})")
    print(f"cost for 1 lakh documents: ${c * 100_000:.2f}  (~₹{c * 100_000 * USD_TO_INR:,.0f})")