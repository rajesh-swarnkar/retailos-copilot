import os, psycopg
from dotenv import load_dotenv
load_dotenv(override=True)

url = os.environ["DATABASE_URL"]


with psycopg.connect(url) as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    print(conn.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone())