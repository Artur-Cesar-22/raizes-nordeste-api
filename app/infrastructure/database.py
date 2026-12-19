import os
from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv("RAIZES_DATABASE_URL", "sqlite:///./raizes_nordeste.db")


def _configurar_conexao_sqlite(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def criar_engine(database_url: str = DATABASE_URL):
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False, "timeout": 30}

    eng = create_engine(database_url, connect_args=connect_args)
    if database_url.startswith("sqlite"):
        event.listen(eng, "connect", _configurar_conexao_sqlite)
    return eng


engine = criar_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def criar_tabelas(target_engine=None) -> None:
    import app.infrastructure.models  # noqa: F401 — garante registro dos modelos no metadata

    Base.metadata.create_all(bind=target_engine or engine)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session


def iniciar_transacao_escrita(session: Session) -> None:
    """Inicia uma transação de escrita imediata no SQLite para serializar escritores concorrentes."""
    bind = session.get_bind()
    if bind is not None and bind.dialect.name == "sqlite":
        if session.in_transaction():
            session.rollback()
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
    else:
        if not session.in_transaction():
            session.begin()