import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5432/kb_hub"
)


def connect():
    return psycopg.connect(DATABASE_URL)


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS resources (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                category TEXT,
                url_or_path TEXT,
                description TEXT,
                tags TEXT,
                created_at TIMESTAMPTZ DEFAULT now()
            )""")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS actions_log (
                id SERIAL PRIMARY KEY,
                action TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMPTZ DEFAULT now()
            )""")


def log_action(action: str, details: str = ""):
    with connect() as conn:
        conn.execute(
            "INSERT INTO actions_log (action, details) VALUES (%s, %s)",
            (action, details),
        )


def add_resource(
    title, resource_type, category="", url_or_path="", description="", tags=""
):
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO resources (title, resource_type, category, url_or_path, description, tags)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            (title, resource_type, category, url_or_path, description, tags),
        )
        return cur.fetchone()[0]


def get_all_resources():
    with connect() as conn:
        return conn.execute(
            "SELECT id, title, resource_type, category, url_or_path FROM resources ORDER BY id"
        ).fetchall()


def search_resources(query):
    with connect() as conn:
        return conn.execute(
            """SELECT id, title, resource_type, category, url_or_path FROM resources
               WHERE title ILIKE %s OR description ILIKE %s OR tags ILIKE %s ORDER BY id""",
            (f"%{query}%", f"%{query}%", f"%{query}%"),
        ).fetchall()


def delete_resource(resource_id):
    with connect() as conn:
        conn.execute("DELETE FROM resources WHERE id = %s", (resource_id,))
