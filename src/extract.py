import os
from google import genai
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-3.8-flash"

class KYC(BaseModel):
    full_name: str
    date_of_birth: str
    id_number: str
    address: str

text = """Applicant: Rahul Verma, born 14 March 1990.
PAN: ABCDE1234F. Lives at 22 MG Road, Kanpur, UP 208001."""

resp = client.models.generate_content(
    model=MODEL,
    contents=f"Extract the KYC fields (date as YYYY-MM-DD):\n{text}",
    config={"response_mime_type": "application/json", "response_schema": KYC},
)
print(resp.parsed)
u = resp.usage_metadata
print("tokens in/out:", u.prompt_token_count, u.candidates_token_count)