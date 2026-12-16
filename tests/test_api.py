"""Automated tests for Coding Tasks Catalog API (AC-1 through AC-5)."""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.validator import validate_ai_proposal


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide a TestClient with an isolated temporary JSON storage."""
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setenv("TASKS_STORAGE_PATH", str(storage_file))
    monkeypatch.setenv("AI_PROVIDER_MODE", "mock")
    return TestClient(app)


def test_list_tasks_initial(client: TestClient) -> None:
    """AC-1: GET /tasks returns 200 and an empty list initially."""
    resp = client.get("/tasks")
    assert resp.status_code == 200
    assert resp.json() == []


def test_manual_create_success(client: TestClient) -> None:
    """AC-1: POST /tasks creates a task and preserves existing records."""
    payload = {
        "title": "Пошук у ширину",
        "topic": "графи",
        "difficulty": "medium",
        "estimated_minutes": 30,
    }
    resp = client.post("/tasks", json=payload)
    assert resp.status_code == 201
    created = resp.json()
    assert created["id"].startswith("task-")
    for k, v in payload.items():
        assert created[k] == v

    listed = client.get("/tasks").json()
    assert listed == [created]


def test_manual_create_invalid_rejected(client: TestClient) -> None:
    """AC-2: Invalid manual input returns 422 and leaves existing records untouched."""
    seed = {
        "title": "Стек на масиві",
        "topic": "структури даних",
        "difficulty": "easy",
        "estimated_minutes": 15,
    }
    assert client.post("/tasks", json=seed).status_code == 201
    before = client.get("/tasks").json()

    invalid = {
        "title": "Хибна задача",
        "topic": "алгоритми",
        "difficulty": "easy",
        "estimated_minutes": -5,
    }
    resp = client.post("/tasks", json=invalid)
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "rejected"
    assert body["saved"] is False
    assert client.get("/tasks").json() == before


def test_ai_create_success(client: TestClient) -> None:
    """AC-3: Valid AI proposal creates exactly one record and returns 201."""
    before = client.get("/tasks").json()
    resp = client.post(
        "/tasks/from-text",
        json={"text": "Легенька задачка на пів години про сортування масивів: 'Сортування бульбашкою'."},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "created"
    assert body["task"]["title"] == "Сортування бульбашкою"
    assert body["task"]["difficulty"] == "easy"
    assert body["task"]["estimated_minutes"] == 30

    after = client.get("/tasks").json()
    assert len(after) == len(before) + 1
    assert body["task"] in after


def test_ai_incomplete_needs_clarification(client: TestClient) -> None:
    """AC-4: Incomplete text returns 422 needs_clarification without changing storage."""
    before = client.get("/tasks").json()
    resp = client.post(
        "/tasks/from-text",
        json={"text": "Додай задачу про бінарне дерево пошуку."},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "needs_clarification"
    assert body["saved"] is False
    assert client.get("/tasks").json() == before


def test_ai_rejected_schema(client: TestClient) -> None:
    """AC-4: Structurally invalid AI proposal returns 422 rejected_schema without saving."""
    before = client.get("/tasks").json()
    resp = client.post(
        "/tasks/from-text",
        json={"text": "Задача 'Швидке сортування', тема алгоритми, складність medium, час 35 хв."},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "rejected_schema"
    assert body["saved"] is False
    assert client.get("/tasks").json() == before


def test_ai_rejected_semantic(client: TestClient) -> None:
    """AC-4: Semantically inconsistent AI proposal returns 422 rejected_semantic without saving."""
    before = client.get("/tasks").json()
    resp = client.post(
        "/tasks/from-text",
        json={"text": "Задача 'Хеш-таблиця', тема структури даних, складність medium, час 25 хв."},
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "rejected_semantic"
    assert "25" in body["reason"] and "52" in body["reason"]
    assert body["saved"] is False
    assert client.get("/tasks").json() == before


def test_ai_unavailable_and_manual_works(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-5: AI failure returns 503 without altering data, while manual path keeps working."""
    before = client.get("/tasks").json()
    monkeypatch.setenv("AI_PROVIDER_MODE", "unavailable")

    ai_resp = client.post(
        "/tasks/from-text",
        json={"text": "Задача 'Бінарний пошук', тема алгоритми, складність easy, час 15 хв."},
    )
    assert ai_resp.status_code == 503
    assert ai_resp.json()["status"] == "ai_unavailable"
    assert ai_resp.json()["saved"] is False
    assert client.get("/tasks").json() == before

    manual_resp = client.post(
        "/tasks",
        json={
            "title": "Лінійний пошук",
            "topic": "алгоритми",
            "difficulty": "easy",
            "estimated_minutes": 10,
        },
    )
    assert manual_resp.status_code == 201
    after = client.get("/tasks").json()
    assert len(after) == len(before) + 1


def test_validator_sensitivity_to_wrong_number() -> None:
    """Sensitivity check: validator catches subtle numeric mismatch even when schema is valid."""
    outcome = validate_ai_proposal(
        "Задача 'Дерево відрізків', тема структури даних, складність hard, час 40 хв.",
        {
            "status": "proposal",
            "proposal": {
                "title": "Дерево відрізків",
                "topic": "структури даних",
                "difficulty": "hard",
                "estimated_minutes": 400 if False else 45,  # valid int in [5, 180], wrong value
            },
        },
    )
    assert outcome.status == "rejected_semantic"
