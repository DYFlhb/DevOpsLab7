import os
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Settings are required at import time; no PostgreSQL connection is used.
for key, value in {"DB_ADDR": "localhost", "DB_USER": "test",
                   "DB_PASSWORD": "test", "DB_NAME": "test"}.items():
    os.environ.setdefault(key, value)

from user_backend.__main__ import app
from user_backend.models.base import Base
from user_backend.models.user import User
from user_backend.routers import user as user_router

client = TestClient(app)
users = [
    {"id": 1, "name": "Ivan Ivanov", "age": 25, "male": True},
    {"id": 2, "name": "Petr Petrov", "age": 30, "male": True},
]


@pytest.fixture(autouse=True)
def fresh_database(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([User(**data) for data in users])
        db.commit()

    @contextmanager
    def database():
        with Session(engine) as db:
            yield db

    monkeypatch.setattr(user_router, "Database", database)
    yield
    engine.dispose()


def test_get_existed_user():
    response = client.get("/api/v1/users/1")
    assert response.status_code == 200
    assert response.json() == users[0]


def test_get_unexisted_user():
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_create_user():
    payload = {"name": "Anna Smirnova", "age": 22, "male": False}
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code == 201
    assert response.json() == 3
    created = client.get("/api/v1/users/3")
    assert created.status_code == 200
    assert created.json() == {"id": 3, **payload}


def test_create_user_invalid_data():
    response = client.post("/api/v1/users/", json={"age": 22})
    assert response.status_code == 422


def test_update_user_name():
    response = client.put("/api/v1/users/1", json={"name": "Ivan Updated"})
    assert response.status_code == 204
    assert not response.content
    updated = client.get("/api/v1/users/1")
    assert updated.status_code == 200
    assert updated.json() == {**users[0], "name": "Ivan Updated"}


def test_delete_user():
    response = client.delete("/api/v1/users", params={"user_id": 2})
    assert response.status_code == 204
    assert not response.content
    assert client.get("/api/v1/users/2").status_code == 404
