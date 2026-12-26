from pathlib import Path
from dotenv import dotenv_values
from sqlalchemy import create_engine, URL, text
from sqlalchemy.exc import SQLAlchemyError

config = dotenv_values(
    Path(__file__).resolve().parents[1] / ".env"
)

engine = create_engine(
    URL.create(
        "postgresql+pg8000",
        username="vulnscope",
        password=config["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=55432,
        database="vulnscope"
    ),
    pool_pre_ping=True,
    connect_args={"timeout": 3}
)

def check_database():
    try:
        with engine.connect() as connection:
            return connection.scalar(text("SELECT 1")) == 1
    except SQLAlchemyError:
        return False

