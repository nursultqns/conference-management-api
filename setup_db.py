from pathlib import Path

import sqlparse
from sqlalchemy import create_engine, text

from database import engine

TEST_DB = "conference_management_test"
BASE_DIR = Path(__file__).resolve().parent

def create_test_database():
    with engine.connect().execution_options(
        isolation_level="AUTOCOMMIT"
    ) as conn:

        exists = conn.execute(
            text("""
                SELECT 1
                FROM pg_database
                WHERE datname = :db_name
            """),
            {"db_name": TEST_DB}
        ).scalar()

        if not exists:
            conn.exec_driver_sql(
                f'CREATE DATABASE "{TEST_DB}"'
            )
            print("Test database created!")
        else:
            print("Test database already exists")

def execute_sql_file(conn, filename):
    path = BASE_DIR / filename
    sql = path.read_text(encoding="utf-8")

    statements = sqlparse.split(sql)

    for statement in statements:
        if statement.strip():
            conn.exec_driver_sql(statement)
            print(f'Executed SQL:\n{statement}\n')

def setup_database():
    create_test_database()

    test_engine = create_engine(
        engine.url.set(database=TEST_DB)
    )

    with test_engine.begin() as conn:
        existing = conn.execute(
            text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
            """)
        ).scalars().all()

        if existing:
            raise RuntimeError(
                "Test database already contains tables. "
                "Setup requires empty database. "
            )

        print("Creating tables...")
        execute_sql_file(conn, "schema.sql")

        print("Inserting sample data...")
        execute_sql_file(conn, "seed.sql")

        tables = conn.execute(
            text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
        ).scalars().all()

        print("\n- TABLE COUNTS -")

        for table in tables:
            count = conn.exec_driver_sql(
                f'SELECT COUNT(*) FROM "{table}"'
            ).scalar_one()

            print(f"{table}: {count}")

        print(f"\nTotal tables: {len(tables)}")

    test_engine.dispose()
    print("Database setup completed!")


if __name__ == "__main__":
    setup_database()