from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.config.settings import settings

engine = create_engine(
    settings.database_url,
    echo=False,
)


def create_db_and_tables() -> None:
    """Create all tables defined in SQLModel metadata."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a DB session per request."""
    with Session(engine) as session:
        yield session
