import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import Base


def database(url: str | None = None) -> sessionmaker[Session]:
    url = url or os.getenv("DATABASE_URL", "sqlite:///minutemate.db")
    engine = create_engine(
        url.replace("postgresql://", "postgresql+psycopg://", 1), hide_parameters=True
    )
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
