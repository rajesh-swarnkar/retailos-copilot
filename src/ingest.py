import os
import time
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from pypdf import PdfReader
from google import genai
from google.genai import errors
from dotenv import load_dotenv

load_dotenv(override=True)
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
DB_URL = os.environ["DATABASE_URL"]
EMBED_MODEL = "gemini-embedding-001"
DIM = 768
DOCS_DIR = Path("data/docs")

CHUNK_SIZE = 1000      # characters per chunk
CHUNK_OVERLAP = 150    # repeated characters so ideas aren't cut in half
BATCH = 20             # chunks per embedding call (free-tier friendly)


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(path)
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def chunk_text(text: str) -> list[str]:
    """Split on paragraphs, then pack paragraphs into ~CHUNK_SIZE chunks with overlap."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= CHUNK_SIZE:
            current = f"{current}\n\n{para}" if current else para
        else:
            if current:
                chunks.append(current)
            # long paragraph: hard-split it
            while len(para) > CHUNK_SIZE:
                chunks.append(para[:CHUNK_SIZE])
                para = para[CHUNK_SIZE - CHUNK_OVERLAP:]
            tail = current[-CHUNK_OVERLAP:] if current else ""
            current = f"{tail}\n\n{para}" if tail else para
    if current:
        chunks.append(current)
    return chunks


def embed(texts: list[str]) -> list[np.ndarray]:
    for attempt in range(1, 4):
        try:
            r = client.models.embed_content(
                model=EMBED_MODEL,
                contents=texts,
                config={"output_dimensionality": DIM, "task_type": "RETRIEVAL_DOCUMENT"},
            )
            return [np.array(e.values, dtype=np.float32) for e in r.embeddings]
        except errors.APIError as e:
            if e.code in (429, 500, 503) and attempt < 3:
                print(f"  embed failed ({e.code}), retrying in {10 * attempt}s...")
                time.sleep(10 * attempt)
            else:
                raise


def setup_db(conn):
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS doc_chunks (
            id          BIGSERIAL PRIMARY KEY,
            source      TEXT NOT NULL,
            chunk_index INT  NOT NULL,
            content     TEXT NOT NULL,
            embedding   VECTOR({DIM}) NOT NULL
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS doc_chunks_embedding_idx
        ON doc_chunks USING hnsw (embedding vector_cosine_ops)
    """)


def main():
    files = [p for p in DOCS_DIR.glob("**/*") if p.suffix.lower() in (".md", ".txt", ".pdf")]
    if not files:
        print(f"No .md/.txt/.pdf files found in {DOCS_DIR}")
        return

    with psycopg.connect(DB_URL, autocommit=True) as conn:
        setup_db(conn)
        total = 0
        for path in files:
            source = path.relative_to(DOCS_DIR).as_posix()
            text = read_file(path)
            chunks = chunk_text(text)
            if not chunks:
                print(f"Skipping {source}: no text")
                continue

            # re-running is safe: replace this file's old chunks
            conn.execute("DELETE FROM doc_chunks WHERE source = %s", (source,))

            for i in range(0, len(chunks), BATCH):
                batch = chunks[i:i + BATCH]
                vectors = embed(batch)
                with conn.cursor() as cur:
                    cur.executemany(
                        "INSERT INTO doc_chunks (source, chunk_index, content, embedding) "
                        "VALUES (%s, %s, %s, %s)",
                        [(source, i + j, c, v) for j, (c, v) in enumerate(zip(batch, vectors))],
                    )
            print(f"{source}: {len(chunks)} chunks")
            total += len(chunks)

        count = conn.execute("SELECT COUNT(*) FROM doc_chunks").fetchone()[0]
        print(f"\nDone. Ingested {total} chunks this run. Table now has {count} chunks.")


if __name__ == "__main__":
    main()