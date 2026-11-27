import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if database_url:
    db_url = make_url(database_url)

    if db_url.drivername in ("postgresql", "postgres"):
        db_url = db_url.set(
            drivername="postgresql+psycopg"
        )

else:
    db_url = URL.create(
        drivername="postgresql+psycopg",
        username="postgres",
        password=os.environ["DB_PASSWORD"],
        host="localhost",
        port=5432,
        database="conference_management"
    )

engine = create_engine(
    db_url,
    pool_pre_ping=True
)
