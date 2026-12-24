# RetailOS Copilot

AI features added to an existing enterprise system: structured document extraction,
RAG over business documents, a tool-using agent, an MCP server and evaluations.
Built step by step as a forward-deployed-engineering portfolio project.

## Module 1 – KYC document extraction ✅

**Problem:** Onboarding teams retype customer details from KYC forms by hand. It's slow and error-prone.

**Solution:** A PDF goes in and validated, structured JSON comes out.

- Reads text from PDFs with `pypdf`
- Gemini returns JSON in a fixed schema; Pydantic validates every field
- Handles Indian DD/MM/YYYY dates (found and fixed a date-ambiguity issue)
- Retries on rate limits (429) and server errors (500/503) with backoff
- Logs tokens, latency and cost per document

**Results on a sample form**

| Metric | Value |
|---|---|
| Latency | [X.XX] s |
| Tokens in / out | [112] / [84] |
| Cost per document (paid tier) | $[0.0000XX] |
| Cost for 1 lakh documents | $[XX] (~₹[XX,XXX]) |

## Tech stack
Python 3.14 · Google Gemini (`gemini-3.8-flash`, `gemini-embedding-001`) ·
Pydantic · PostgreSQL + pgvector (Docker) · pypdf

## Run it
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
# create .env with GEMINI_API_KEY and DATABASE_URL
docker run -d --name pgvector -e POSTGRES_PASSWORD=postgres -p 5440:5432 pgvector/pgvector:pg16
python src/extract.py data/kyc_form.pdf
```

## Privacy note
Uses the Gemini free tier with **synthetic test data only**. Free-tier inputs may be
used by Google to improve its products, so real customer data needs a paid tier
or a private deployment.

## Roadmap
- [x] Structured extraction from PDFs
- [ ] RAG over RetailOS docs with citations (pgvector)
- [ ] Agent that calls RetailOS APIs with human approval
- [ ] MCP server for Claude Desktop
- [ ] Evals, tracing and security hardening
- [ ] Docker + AWS deployment and demo video