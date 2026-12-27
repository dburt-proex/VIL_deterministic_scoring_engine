from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.store import audit_store

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_score_persists_audit_record(tmp_path):
    original_path = audit_store.path
    audit_store.path = Path(tmp_path) / "audit_log.jsonl"
    audit_store.path.parent.mkdir(parents=True, exist_ok=True)

    try:
        payload = {
            "source": "website_form",
            "signal_type": "lead",
            "content": "A construction client has budget, urgency, estimate follow-up problems, and wants routing automation.",
            "metadata": {"industry": "construction", "workflow": "lead intake"},
            "source_pointers": [{"type": "form", "value": "website intake"}],
            "risk_flags": [],
        }
        response = client.post("/score", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["route"] in {"PASS", "REVIEW", "CLARIFY", "ARCHIVE", "HALT"}
        assert body["audit"]["audit_id"].startswith("audit_")

        audit_response = client.get("/audits")
        assert audit_response.status_code == 200
        assert len(audit_response.json()) == 1

        metrics_response = client.get("/metrics")
        assert metrics_response.status_code == 200
        assert metrics_response.json()["total_signals"] == 1
    finally:
        audit_store.path = original_path


def test_config_exposes_decision_controls():
    response = client.get("/config")
    assert response.status_code == 200
    body = response.json()
    assert "weights" in body
    assert "thresholds" in body
    assert "routes" in body
    assert body["decision_rule"] == "vil_score = min(weighted_signal_score, verifiability_score)"


def test_invalid_score_payload_returns_validation_error():
    response = client.post("/score", json={"content": "missing required source"})
    assert response.status_code == 422


def test_examples_endpoint_returns_repository_fixtures():
    response = client.get("/examples")
    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {
        "lead_intake", "content_opportunity", "low_context"
    }


def test_audit_filtering_and_exports(tmp_path):
    original_path = audit_store.path
    audit_store.path = Path(tmp_path) / "audit_log.jsonl"
    audit_store.path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": ' \t=HYPERLINK("https://example.invalid")',
        "signal_type": "lead",
        "content": "Sensitive raw content should not appear in exports.",
        "metadata": {},
        "risk_flags": [],
    }
    try:
        scored = client.post("/score", json=payload)
        assert scored.status_code == 200
        created = scored.json()
        date_filter = created["audit"]["created_at"][:10]
        filtered = client.get(
            "/audits",
            params={"route": created["route"], "from": date_filter, "to": date_filter,
                    "search": created["source"], "limit": 10},
        )
        assert filtered.status_code == 200
        assert len(filtered.json()) == 1

        csv_response = client.get("/audits/export", params={"format": "csv"})
        assert csv_response.status_code == 200
        assert "' \t=HYPERLINK" in csv_response.text
        assert "Sensitive raw content" not in csv_response.text

        json_response = client.get("/audits/export", params={"format": "json"})
        assert json_response.status_code == 200
        assert len(json_response.json()) == 1
        assert "Sensitive raw content" not in json_response.text
        assert "content_preview" not in json_response.json()[0]
    finally:
        audit_store.path = original_path


def test_audit_export_rejects_invalid_format():
    assert client.get("/audits/export?format=xml").status_code == 422
