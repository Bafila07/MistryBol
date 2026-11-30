"""End-to-end tests using an isolated SQLite database per test."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "isolated" / "test.db"
    monkeypatch.setenv("MISTRYBOL_DB_PATH", str(db_file))
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    import database
    import parser
    import main
    importlib.reload(database)
    importlib.reload(parser)
    importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client


def _command(client: TestClient, transcript: str, confidence: float = 0.95) -> dict:
    response = client.post("/api/voice-command", json={"transcript": transcript, "confidence": confidence})
    assert response.status_code == 200
    return response.json()


def test_health_and_seeded_jobs(client: TestClient):
    health = client.get("/api/health").json()
    data = client.get("/api/jobs").json()
    assert health["status"] == "ok"
    assert "key not set" in health["cloud_ai_status"]
    assert len(data["jobs"]) == 3
    assert {job["customer_name"] for job in data["jobs"]} == {"Sharma ji", "Verma ji", "Khan bhai"}
    assert data["jobs"][0]["vehicle_model"] == "Bajaj Pulsar 150"


def test_create_job_with_hindi_number(client: TestClient):
    result = _command(client, "Ramesh ji ki Shine, brake shoe aur oil badalna hai, estimate saade nau sau")
    assert result["intent"] == "CREATE_JOB"
    assert result["job_card"]["total_estimate"] == 950
    assert result["job_card"]["status"] == "Diagnosed"
    assert sum(item["price"] for item in result["job_card"]["items"]) == 950


def test_add_item_to_named_job(client: TestClient):
    result = _command(client, "Sharma ji ki Splendor mein 150 ka spark plug aur jod do")
    assert result["intent"] == "ADD_ITEM"
    assert result["job_card"]["total_estimate"] == 2000
    assert result["job_card"]["items"][-1] == {"name": "Spark Plug", "price": 150}


def test_duplicate_customer_requires_vehicle_disambiguation(client: TestClient):
    result = _command(client, "Sharma ji ki Activa, battery badalni hai")
    assert result["intent"] == "CREATE_JOB"
    ambiguous = _command(client, "Sharma ji ki gaadi ready hai")
    assert ambiguous["needs_disambiguation"] is True
    assert ambiguous["intent"] == "DISAMBIGUATE"


def test_mark_ready_and_whatsapp_receipt(client: TestClient):
    marked = _command(client, "Sharma ji ki Splendor ready hai")
    assert marked["job_card"]["status"] == "Ready"
    receipt = _command(client, "Sharma ji ki Splendor ko WhatsApp pe estimate bhej do")
    assert receipt["open_whatsapp_modal"] is True
    assert "Hero Splendor" in receipt["whatsapp_text"]


def test_undo_restores_prior_state(client: TestClient):
    before = client.get("/api/jobs").json()["jobs"]
    _command(client, "Sharma ji ki Splendor ready hai")
    undone = _command(client, "Undo karo")
    assert undone["intent"] == "UNDO"
    assert undone["jobs"] == before


def test_low_confidence_does_not_mutate_jobs(client: TestClient):
    before = client.get("/api/jobs").json()["jobs"]
    low = _command(client, "Ramesh ki Shine brake badlo", confidence=0.2)
    empty = _command(client, "")
    assert low["intent"] == "LOW_CONFIDENCE"
    assert empty["intent"] == "LOW_CONFIDENCE"
    assert low["jobs"] == before
    assert empty["jobs"] == before


@pytest.mark.parametrize("transcript,vehicle,total", [
    ("शर्मा जी की स्प्लेंडर क्लच प्लेट और इंजन ऑयल १८५०", "Hero Splendor", 1850),
    ("रमेश जी की शाइन ब्रेक शू और ऑयल साढ़े नौ सौ", "Honda Shine", 950),
    ("Ramesh Splendor clutch plate 1200", "Hero Splendor", 1200),
    ("Activa oil change 500", "Honda Activa 6G", 500),
])
def test_hindi_and_short_commands(client, transcript, vehicle, total):
    result = _command(client, transcript)
    assert result["intent"] == "CREATE_JOB"
    assert result["job_card"]["vehicle_model"] == vehicle
    assert result["job_card"]["total_estimate"] == total
    assert sum(item["price"] for item in result["job_card"]["items"]) == total


def test_unknown_repair_gets_labor_card(client):
    result = _command(client, "check strange engine vibration")
    assert result["job_card"]["items"][0]["name"] == "Repair / Labor"


def test_hindi_add_and_undo(client):
    before = client.get("/api/jobs").json()["jobs"]
    result = _command(client, "शर्मा जी की स्प्लेंडर में स्पार्क प्लग १५० जोड़ दो")
    assert result["intent"] == "ADD_ITEM"
    assert result["job_card"]["total_estimate"] == 2000
    assert _command(client, "अंडू करो")["jobs"] == before


def test_unknown_customer_does_not_change_latest_card(client):
    before = client.get("/api/jobs").json()["jobs"]
    result = _command(client, "Patel ji ki Splendor ready hai")
    assert result["jobs"] == before


@pytest.mark.parametrize("command,intent,keep", [
    ("new voice", "NEW_SESSION", True),
    ("stop", "STOP_LISTENING", False),
    ("स्टॉप", "STOP_LISTENING", False),
])
def test_session_controls_do_not_create_cards(client, command, intent, keep):
    before = client.get("/api/jobs").json()["jobs"]
    result = _command(client, command)
    assert result["intent"] == intent
    assert result["keep_listening"] is keep
    assert result["jobs"] == before


def test_reject_restores_snapshot(client):
    before = client.get("/api/jobs").json()["jobs"]
    _command(client, "Ramesh Splendor clutch 1200")
    assert _command(client, "हटा दो")["jobs"] == before


def test_tts_service_failure_is_503(client, monkeypatch):
    import sys
    from types import SimpleNamespace
    def unavailable(*args, **kwargs):
        raise ConnectionError("offline")
    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=unavailable))
    response = client.post("/api/tts", json={"text": "कार्ड तैयार है।"})
    assert response.status_code == 503
    assert client.post("/api/tts", json={"text": ""}).status_code == 422
