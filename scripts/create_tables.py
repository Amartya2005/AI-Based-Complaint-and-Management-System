"""
create_tables.py  -- idempotent schema bootstrap
Run once (or safely multiple times):
    python create_tables.py          # from the project root
    python scripts/create_tables.py

Works with SQLite (default) and MySQL/MariaDB. For MySQL the database named in
DATABASE_URL is created first if it does not exist.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import get_settings

settings = get_settings()


def ensure_database() -> None:
    url = make_url(settings.DATABASE_URL)
    if url.get_backend_name() != "mysql":
        print(f"[OK] Using {url.get_backend_name()} database: {url.database}")
        return
    dbname = url.database
    server_engine = create_engine(url.set(database=None))
    with server_engine.connect() as conn:
        conn.execute(
            text(f"CREATE DATABASE IF NOT EXISTS `{dbname}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        )
        conn.commit()
    server_engine.dispose()
    print(f"[OK] Database '{dbname}' is ready.")


def create_tables() -> None:
    from app.database import Base, create_all_tables

    create_all_tables()
    print("[OK] All tables created (or already exist):")
    for table in Base.metadata.sorted_tables:
        print(f"     - {table.name}")


if __name__ == "__main__":
    print("=" * 50)
    print("  Database Bootstrap")
    print("=" * 50)
    ensure_database()
    create_tables()
    print()
    print("Done! Run 'python seed.py' next to load demo users, departments and complaints.")
