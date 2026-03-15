import sqlite3

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.database import Base, get_db
from app.models.models import Playlist, PlaylistSong, Song, SpotifyToken
from app.main import app
from starlette.testclient import TestClient
import pytest

# in-memory SQLite engine for tests using a shared StaticPool for threading

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# enforce foreign key constraints on SQLite (mirror production behaviour)

@event.listens_for(test_engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# create tables once when conftest imported
Base.metadata.create_all(bind=test_engine)


# session fixture

@pytest.fixture(scope="function")
def db_session():
    """Provide a session with connection-scoped isolation via nested savepoints."""
    # Create a dedicated connection for this test
    connection = test_engine.connect()
    # Begin outer transaction on the connection
    outer_trans = connection.begin()
    
    # Create session bound to the connection
    db = TestSessionLocal(bind=connection)
    # Register listener to restart nested transaction after commits
    @event.listens_for(db, "after_transaction_end")
    def restart_savepoint(session, transaction):
        if not session.in_transaction():
            session.begin_nested()
    
    # Begin the first nested transaction (SAVEPOINT)
    db.begin_nested()
    
    try:
        yield db
    finally:
        db.close()
        outer_trans.rollback()
        connection.close()


# client fixture overrides get_db and seeds system playlists


@pytest.fixture(scope="function")
def client():
    # override the dependency
    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # seed system playlists if missing
    session = TestSessionLocal()
    try:
        system_names = [
            "Workout Playlist",
            "Relax Playlist",
            "Trending Playlist",
            "Jazz Playlist",
        ]
        for name in system_names:
            existing = session.query(Playlist).filter_by(name=name).first()
            if existing is None:
                session.add(Playlist(name=name, type="system"))
        session.commit()
    finally:
        session.close()

    with TestClient(app) as c:
        yield c

    # teardown - clear rows in dependency order
    session = TestSessionLocal()
    try:
        session.query(PlaylistSong).delete()
        session.query(Song).delete()
        session.query(SpotifyToken).delete()
        session.query(Playlist).delete()
        session.commit()
    finally:
        session.close()

    app.dependency_overrides.clear()