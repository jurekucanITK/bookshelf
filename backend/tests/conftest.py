"""Skupne nastavitve testov. Testi tecejo na loceni bazi (glej DATABASE_URL spodaj)."""

import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/bookshelf_test"
)
os.environ.setdefault("FIREBASE_CREDENTIALS", "tests/no-firebase-key.json")

from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.auth import get_token_claims
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Edition, ReadingEntry, ReadingSession, ReadingStatus, User, Work

TEST_CLAIMS = {"uid": "test-uid", "email": "test@example.com"}


@pytest.fixture(scope="session", autouse=True)
def migrate():
    if not (engine.url.database or "").endswith("_test"):
        pytest.exit(f"DATABASE_URL must point to a *_test database, not {engine.url.database}")
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client(db):
    app.dependency_overrides[get_token_claims] = lambda: TEST_CLAIMS
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def user(db):
    user = User(id=TEST_CLAIMS["uid"], username="tester", email=TEST_CLAIMS["email"])
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def edition(db):
    work = Work(
        title="The Final Empire",
        author="Brandon Sanderson",
        series="Mistborn",
        series_number=1,
        openlibrary_key="/works/OL5738148W",
    )
    edition = Edition(isbn="9780765311788", openlibrary_key="/books/OL7353617M")
    work.editions.append(edition)
    db.add(work)
    db.commit()
    return edition


@pytest.fixture
def paged_edition(db, edition):
    """Druga izdaja dela iz edition z znanim stevilom strani."""
    paged = Edition(work_id=edition.work_id, publisher="Tor", publish_year=2006, page_count=349)
    db.add(paged)
    db.commit()
    return paged


@pytest.fixture
def other_reading(db, paged_edition):
    """Tekoce branje drugega uporabnika na strani 50 izdaje paged_edition."""
    other = User(id="other-uid", username="other", email="other@example.com")
    entry = ReadingEntry(user=other, work_id=paged_edition.work_id, status=ReadingStatus.reading)
    session = ReadingSession(edition_id=paged_edition.id, current_page=50)
    entry.sessions.append(session)
    db.add(entry)
    db.commit()
    return session


@pytest.fixture
def other_entry(db, edition):
    """Prebrano delo z oceno in recenzijo drugega uporabnika."""
    other = User(id="other-uid", username="other", email="other@example.com")
    entry = ReadingEntry(
        user=other,
        work_id=edition.work_id,
        status=ReadingStatus.read,
        rating=Decimal("4.00"),
        review="Not yours",
    )
    db.add(entry)
    db.commit()
    return entry
