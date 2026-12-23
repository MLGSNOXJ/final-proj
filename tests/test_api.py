import os
import time
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

os.environ.update(
    DATABASE_URL="sqlite://", JWT_SECRET="test" * 12, API_PASSWORD="test-only"
)
from app.main import app, db

flower = dict(sepal_length=5.1, sepal_width=3.5, petal_length=1.4, petal_width=0.2)


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setattr(db, "engine", engine)
    db.Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c
    engine.dispose()


def test_info(client):
    response = client.get("/info")
    assert response.status_code == 200
    assert "ириса" in response.json()["description"]


def test_forward(client):
    response = client.post("/forward", json=flower)
    assert response.status_code == 200
    assert response.json() == dict(id=1, features=flower, species="setosa")
    assert (
        client.post("/forward", json={**flower, "petal_width": -1}).status_code == 422
    )


def test_pages(client):
    for length in [1.4, 6, 1.4, 1.4, 1.4]:
        client.post(
            "/forward",
            json={
                **flower,
                "petal_length": length,
                "petal_width": 2 if length == 6 else 0.2,
            },
        )
    for offset, ids in [(0, [1, 3]), (2, [4, 5]), (4, [])]:
        page = client.get(f"/history?species=setosa&limit=2&offset={offset}")
        assert [row["id"] for row in page.json()] == ids
    assert client.get("/history?species=unknown").json() == []
    for query in ["limit=0", "limit=-1", "offset=-1"]:
        assert client.get("/history?" + query).status_code == 422


def test_delete(client):
    row = client.post("/forward", json=flower).json()
    path = "/history/1"
    assert client.delete(path).status_code == 401
    assert (
        client.post("/token", json=dict(username="admin", password="wrong")).status_code
        == 401
    )
    key = os.environ["JWT_SECRET"]
    for secret, ttl, user, status in [
        (key, -10, "admin", 401),
        ("wrong" * 10, 60, "admin", 401),
        (key, 60, "guest", 403),
    ]:
        token = jwt.encode(
            dict(sub=user, exp=int(time.time()) + ttl), secret, algorithm="HS256"
        )
        assert (
            client.delete(
                path, headers={"Authorization": "Bearer " + token}
            ).status_code
            == status
        )
    assert client.get("/history").json() == [row]
    token = client.post(
        "/token", json=dict(username="admin", password="test-only")
    ).json()["access_token"]
    headers = {"Authorization": "Bearer " + token}
    assert client.delete(path, headers=headers).status_code == 204
    assert client.delete(path, headers=headers).status_code == 404
    assert client.get("/history").json() == []
