"""Test fixtures: isolated temp SQLite DB per test, TestClient with
the API's session factory patched to the temp DB. No network, no
shared state between tests."""

import os
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dreamweaver.db import Base  # noqa: E402
from dreamweaver.integrations.registry import seed_registry  # noqa: E402


@pytest.fixture()
def db_session(tmp_path):
    url = f"sqlite:///{tmp_path}/test.db"
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    seed_registry(session)
    yield session
    session.close()


@pytest.fixture()
def session_factory(db_session):
    def factory():
        # Return a NEW session bound to the same engine for each call,
        # mirroring the production get_session() behaviour.
        return sessionmaker(bind=db_session.get_bind())()
    return factory


@pytest.fixture()
def client(monkeypatch, db_session):
    import dreamweaver.api as api_module

    def patched_get_session():
        return sessionmaker(bind=db_session.get_bind())()

    monkeypatch.setattr(api_module, "get_session", patched_get_session)
    monkeypatch.setattr(api_module, "_session_factory", patched_get_session)
    api_module._alir._audit._session_factory = patched_get_session
    from fastapi.testclient import TestClient

    with TestClient(api_module.app) as test_client:
        yield test_client


SAMPLE_OBJECTIVE = (
    "Build a farm management system that tracks fields and crops, "
    "monitors soil sensors, schedules irrigation, and stores everything "
    "offline with encrypted audit records. Human approval is required "
    "before any irrigation action."
)

MEMORY_OBJECTIVE = (
    "Build an agent memory subsystem that stores memories, retrieves "
    "them by keyword, and reasons over past experiences."
)
