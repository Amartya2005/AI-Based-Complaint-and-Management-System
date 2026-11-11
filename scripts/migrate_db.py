"""
Upgrade helper for databases created by older versions of this project.

Adds any columns that newer models expect but an existing table lacks
(e.g. complaints.priority_*, departments.description, attachments.*).
Safe to run repeatedly; new databases created by create_tables.py do not need it.

    python migrate_db.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import inspect, text

from app.database import create_all_tables, engine

# table -> [(column, DDL type/default)]
COLUMNS_TO_ADD = {
    "complaints": [
        ("priority_score", "INTEGER NOT NULL DEFAULT 0"),
        ("severity_score", "FLOAT NOT NULL DEFAULT 0.0"),
        ("impact_score", "INTEGER NOT NULL DEFAULT 15"),
        ("aging_score", "INTEGER NOT NULL DEFAULT 0"),
        ("priority_level", "VARCHAR(20) NOT NULL DEFAULT 'LOW'"),
    ],
    "departments": [
        ("description", "TEXT NULL"),
        ("head_staff_id", "BIGINT NULL"),
    ],
    "attachments": [
        ("filename", "VARCHAR(255) NOT NULL DEFAULT ''"),
        ("original_name", "VARCHAR(255) NOT NULL DEFAULT ''"),
        ("size_bytes", "INTEGER NOT NULL DEFAULT 0"),
        ("mime_type", "VARCHAR(255) NOT NULL DEFAULT 'application/octet-stream'"),
        ("uploaded_by", "BIGINT NULL"),
        ("created_at", "DATETIME NULL"),
    ],
}

INDEXES = [
    ("idx_complaints_priority", "complaints", "priority_score"),
    ("idx_complaints_status_priority", "complaints", "status, priority_score"),
    ("idx_complaints_created_at", "complaints", "created_at"),
]


def migrate_database() -> None:
    print(f"Migrating database at {engine.url.render_as_string(hide_password=True)} ...")
    # Create any tables that do not exist yet (e.g. staff_ratings).
    create_all_tables()

    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, columns in COLUMNS_TO_ADD.items():
            if not inspector.has_table(table):
                continue
            existing = {col["name"] for col in inspector.get_columns(table)}
            for name, ddl in columns:
                if name in existing:
                    print(f"[-] {table}.{name} already exists. Skipping.")
                    continue
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                print(f"[OK] Added column {table}.{name}.")

        existing_indexes = {idx["name"] for idx in inspector.get_indexes("complaints")}
        for name, table, cols in INDEXES:
            if name in existing_indexes:
                print(f"[-] Index {name} already exists. Skipping.")
                continue
            conn.execute(text(f"CREATE INDEX {name} ON {table} ({cols})"))
            print(f"[OK] Created index {name}.")

    print("Migration complete.")


if __name__ == "__main__":
    migrate_database()
