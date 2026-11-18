import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app as fastapi_app
from app.db.database import Base
from app.db.dependencies import get_db
import app.models


@pytest.fixture
def client():
    # Create an isolated in-memory SQLite database
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    # Override the real database dependency
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(fastapi_app) as test_client:
            yield test_client
    finally:
        fastapi_app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def test_application_crud_flow(client):
    # CREATE
    create_response = client.post(
        "/api/v1/applications/",
        json={
            "name": "Payment Service",
            "description": "Handles payments",
            "environment": "development",
        },
    )

    assert create_response.status_code == 201

    application = create_response.json()
    application_id = application["id"]

    assert application["name"] == "Payment Service"

    # READ ALL
    list_response = client.get("/api/v1/applications/")

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    # READ ONE
    get_response = client.get(
        f"/api/v1/applications/{application_id}"
    )

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "Payment Service"

    # UPDATE
    update_response = client.put(
        f"/api/v1/applications/{application_id}",
        json={"environment": "production"},
    )

    assert update_response.status_code == 200
    assert update_response.json()["environment"] == "production"
    assert update_response.json()["name"] == "Payment Service"

    # DELETE
    delete_response = client.delete(
        f"/api/v1/applications/{application_id}"
    )

    assert delete_response.status_code == 204

    # VERIFY DELETION
    final_response = client.get("/api/v1/applications/")

    assert final_response.status_code == 200
    assert final_response.json() == []


def test_duplicate_application_name(client):
    payload = {
        "name": "Payment Service",
        "description": "Payment processing",
        "environment": "development",
    }

    first_response = client.post(
        "/api/v1/applications/",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/applications/",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "An application with this name already exists"
    )


def test_application_not_found(client):
    get_response = client.get("/api/v1/applications/999")
    assert get_response.status_code == 404

    update_response = client.put(
        "/api/v1/applications/999",
        json={"environment": "production"},
    )
    assert update_response.status_code == 404

    delete_response = client.delete("/api/v1/applications/999")
    assert delete_response.status_code == 404


def test_invalid_application_data(client):
    response = client.post(
        "/api/v1/applications/",
        json={
            "name": "",
            "environment": "development",
        },
    )

    assert response.status_code == 422

def test_update_to_duplicate_application_name(client):
    first = client.post(
        "/api/v1/applications/",
        json={
            "name": "Payment Service",
            "environment": "development",
        },
    )

    second = client.post(
        "/api/v1/applications/",
        json={
            "name": "Authentication Service",
            "environment": "production",
        },
    )

    first_id = first.json()["id"]

    response = client.put(
        f"/api/v1/applications/{first_id}",
        json={"name": "Authentication Service"},
    )

    assert response.status_code == 409

    # Verify the original name was not changed
    verification = client.get(
        f"/api/v1/applications/{first_id}"
    )

    assert verification.json()["name"] == "Payment Service"