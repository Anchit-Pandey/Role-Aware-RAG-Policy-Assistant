import hashlib, os
import psycopg
from psycopg.rows import dict_row

def hash_pw(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex()

def query(sql, params=()):
    with psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row) as con:
        cur = con.execute(sql, params)
        return cur.fetchall() if cur.description else []

def init():
    query("""
    CREATE TABLE IF NOT EXISTS users(username text PRIMARY KEY, pw text, role text);
    CREATE TABLE IF NOT EXISTS documents(id serial PRIMARY KEY, name text,
        visibility text CHECK (visibility IN ('all','hr','admin')), version int DEFAULT 1);
    CREATE TABLE IF NOT EXISTS chunks(id text PRIMARY KEY,
        document_id int REFERENCES documents ON DELETE CASCADE, page int, text text);
    CREATE TABLE IF NOT EXISTS messages(id serial PRIMARY KEY, username text,
        session text, role text, content text);
    """)
    for name in ("admin", "hr", "employee"):
        query("INSERT INTO users VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
              (name, hash_pw(os.environ["DEMO_PASSWORD"], name), name))
