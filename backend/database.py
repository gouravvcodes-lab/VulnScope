from pathlib import Path
import ssl
from settings import DATABASE_URL
from dotenv import dotenv_values
from sqlalchemy import create_engine, URL, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import make_url

config = dotenv_values(
    Path(__file__).resolve().parents[1] / ".env"
)

connect_args = {"timeout": 3}
if DATABASE_URL:
    url = make_url(DATABASE_URL)
    if url.get_backend_name() not in ("postgres", "postgresql"):
        raise RuntimeError("DATABASE_URL must use PostgreSQL")
    # Provider URLs may contain libpq-specific arguments. pg8000 uses
    # an SSLContext; require a verified TLS connection instead.
    url = url.set(drivername="postgresql+pg8000").difference_update_query(
        ["sslmode", "channel_binding"]
    )
    connect_args["ssl_context"] = ssl.create_default_context()
    connect_args["timeout"] = 15
else:
    url = URL.create(
        "postgresql+pg8000",
        username="vulnscope",
        password=config["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=55432,
        database="vulnscope"
    )

engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)

def check_database():
    try:
        with engine.connect() as connection:
            return connection.scalar(text("SELECT 1")) == 1
    except SQLAlchemyError:
        return False

