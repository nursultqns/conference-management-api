import os
from pathlib import Path

import sqlparse
from sqlalchemy import text

from database import engine


def initialize_neon():
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL is not configured")

    base_dir = Path(__file__).resolve().parent

    with engine.begin() as conn:
        existing_tables = conn.execute(
            text("""
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
            """)
        ).scalar_one()

        if existing_tables > 0:
            raise RuntimeError(
                "Database already contains tables. Initialization cancelled."
            )

        for filename in ["schema.sql", "seed.sql"]:
            sql_file = base_dir / filename

            statements = sqlparse.split(
                sql_file.read_text(encoding="utf-8")
            )

            print(f"Executing {filename}...")

            for statement in statements:
                if statement.strip():
                    conn.exec_driver_sql(statement)

    print("Database initialized successfully!")


if __name__ == "__main__":
    initialize_neon()
