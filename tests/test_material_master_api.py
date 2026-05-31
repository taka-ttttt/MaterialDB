from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from materialdb.api.db.base import Base
from materialdb.api.db.session import get_session
from materialdb.api.main import app

ADMIN_HEADERS = {"X-Dev-User": "admin", "X-Dev-Groups": "material-db-admin"}
VIEWER_HEADERS = {"X-Dev-User": "viewer", "X-Dev-Groups": "material-db-viewer"}


@pytest.fixture
def client() -> Generator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_session() -> Generator[Session]:
        with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_viewer_can_read_but_cannot_create_category(client: TestClient) -> None:
    response = client.get("/material-categories", headers=VIEWER_HEADERS)
    assert response.status_code == 200
    assert response.json() == []

    response = client.post(
        "/material-categories",
        headers=VIEWER_HEADERS,
        json={"category_code": 10, "category_name": "純銅・高導電銅系"},
    )
    assert response.status_code == 403


def test_admin_can_create_material_master_chain(client: TestClient) -> None:
    category = client.post(
        "/material-categories",
        headers=ADMIN_HEADERS,
        json={"category_code": 11, "category_name": "りん青銅系"},
    )
    assert category.status_code == 201
    category_id = category.json()["id"]

    form = client.post(
        "/material-forms",
        headers=ADMIN_HEADERS,
        json={"form_code": "foil", "form_name": "箔"},
    )
    assert form.status_code == 201
    form_id = form.json()["id"]

    material = client.post(
        "/materials",
        headers=ADMIN_HEADERS,
        json={
            "category_id": category_id,
            "material_code": "C5210",
            "material_name": "C5210",
        },
    )
    assert material.status_code == 201
    material_id = material.json()["id"]

    variant = client.post(
        "/material-variants",
        headers=ADMIN_HEADERS,
        json={
            "material_id": material_id,
            "display_name": "C5210-H",
            "grade_name": "H",
            "grade_status": "known",
            "form_id": form_id,
            "nominal_thickness": "0.02",
            "thickness_unit": "mm",
        },
    )
    assert variant.status_code == 201
    assert variant.json()["display_name"] == "C5210-H"

    variants = client.get(f"/materials/{material_id}/variants", headers=VIEWER_HEADERS)
    assert variants.status_code == 200
    assert len(variants.json()) == 1


def test_unique_constraint_returns_conflict(client: TestClient) -> None:
    payload = {"category_code": 10, "category_name": "純銅・高導電銅系"}
    first = client.post("/material-categories", headers=ADMIN_HEADERS, json=payload)
    assert first.status_code == 201

    second = client.post("/material-categories", headers=ADMIN_HEADERS, json=payload)
    assert second.status_code == 409


def test_delete_deactivates_record(client: TestClient) -> None:
    created = client.post(
        "/material-forms",
        headers=ADMIN_HEADERS,
        json={"form_code": "sheet", "form_name": "板"},
    )
    assert created.status_code == 201
    form_id = created.json()["id"]

    deleted = client.delete(f"/material-forms/{form_id}", headers=ADMIN_HEADERS)
    assert deleted.status_code == 200
    assert deleted.json()["is_active"] is False

    active_list = client.get("/material-forms", headers=VIEWER_HEADERS)
    assert active_list.status_code == 200
    assert active_list.json() == []

    all_records = client.get("/material-forms?include_inactive=true", headers=VIEWER_HEADERS)
    assert all_records.status_code == 200
    assert len(all_records.json()) == 1
