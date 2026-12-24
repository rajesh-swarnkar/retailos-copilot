import os
import sys
import time
import httpx

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from google import genai
from google.genai import errors
from dotenv import load_dotenv
from google.genai import types

load_dotenv(override=True)
client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=30_000,                                       # 30 s max per call
        retry_options=types.HttpRetryOptions(attempts=1),     # we handle retries ourselves
    ),
)
DB_URL = os.environ["DATABASE_URL"]

EMBED_MODEL = "gemini-embedding-001"
CHAT_MODELS = ["gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.8-flash"]
DIM = 768
TOP_K = 7


def embed_query(question: str) -> np.ndarray:
    for attempt in range(1, 4):
        try:
            r = client.models.embed_content(
                model=EMBED_MODEL,
                contents=[question],
                config={"output_dimensionality": DIM, "task_type": "RETRIEVAL_QUERY"},
            )
            return np.array(r.embeddings[0].values, dtype=np.float32)
        except (errors.ServerError, httpx.TimeoutException) as e:
            if attempt < 3:
                print(f"embedding attempt {attempt} failed, retrying...")
                time.sleep(3 * attempt)
            else:
                raise
        except errors.ClientError as e:
            if e.code == 429 and attempt < 3:
                print("embedding rate-limited (429), retrying...")
                time.sleep(10 * attempt)
            else:
                raise


def search(conn, qvec: np.ndarray, k: int = TOP_K):
    # <=> is cosine distance in pgvector; similarity = 1 - distance
    return conn.execute(
        """
        SELECT source, chunk_index, content, 1 - (embedding <=> %s) AS similarity
        FROM doc_chunks
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (qvec, qvec, k),
    ).fetchall()


def answer(question: str, chunks) -> str:
    context = "\n\n".join(
        f"[{i}] (source: {src}, chunk {idx})\n{content}"
        for i, (src, idx, content, _) in enumerate(chunks, start=1)
    )
    prompt = f"""You are an assistant for the RetailOS project team.
Answer the question using ONLY the context below.

Rules:
- After each fact, cite the chunk number like [1] or [2].
- If the question has several parts, answer each part you can from the context.
- For any part the context does not cover, say clearly: "The RetailOS docs don't specify <that part>."
- Only if NOTHING in the context is relevant, reply exactly: "I don't know based on the RetailOS docs."
- Never guess or use outside knowledge. Be concise.

Context:
{context}

Question: {question}"""

    for model in CHAT_MODELS:
        for attempt in range(1, 3):
            try:
                resp = client.models.generate_content(model=model, contents=prompt)
                if model != CHAT_MODELS[0]:
                    print(f"(answered by fallback model {model})")
                return resp.text
            except (errors.ServerError, httpx.TimeoutException) as e:
                # any 5xx (500/502/503/504) or a network timeout -> temporary, retry
                code = getattr(e, "code", "timeout")
                print(f"{model} attempt {attempt} failed ({code})")
                time.sleep(3 * attempt)
            except errors.ClientError as e:
                if e.code == 429:          # rate limit -> temporary, retry
                    print(f"{model} attempt {attempt} rate-limited (429)")
                    time.sleep(10 * attempt)
                else:
                    raise                  # 400/401/404 = our bug, don't hide it
    return "All models are busy right now. Please try again in a minute."


def main():
    question = " ".join(sys.argv[1:]) or "How does sale completion keep stock consistent?"
    start = time.time()

    with psycopg.connect(DB_URL) as conn:
        register_vector(conn)
        chunks = search(conn, embed_query(question))

    print(f"Q: {question}\n")
    print(answer(question, chunks))
    print("\nSources:")
    for i, (src, idx, _, sim) in enumerate(chunks, start=1):
        print(f"  [{i}] {src} (chunk {idx})  similarity={sim:.3f}")
    print(f"\nlatency: {time.time() - start:.2f}s")


if __name__ == "__main__":
    main()