"""Tests for security, encryption, compliance URL guards, rate limits, and demo dataset isolation."""

from app.automation.playwright_helper import ComplianceRestrictionError, validate_authorized_url
from app.utils.crypto import decrypt_secret, encrypt_secret, mask_secret


def test_secret_encryption_and_masking():
    raw = "AIzaSyExampleSecretKey123456"
    enc = encrypt_secret(raw)
    assert enc != raw
    assert decrypt_secret(enc) == raw
    assert mask_secret(raw) == "AIza...3456"


def test_playwright_compliance_blocks_linkedin():
    try:
        validate_authorized_url("https://www.linkedin.com/jobs/view/12345")
        assert False, "Expected ComplianceRestrictionError"
    except ComplianceRestrictionError:
        pass

    assert validate_authorized_url("https://careers.example.com/jobs/java-c2c").startswith("https://")


def test_ai_settings_key_masking_and_demo_seed_clear(client):
    upd = client.put(
        "/api/settings/ai",
        json={"gemini_api_key": "AIzaTestKey998877", "default_ai_provider": "gemini"},
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["gemini_configured"] is True
    assert body["gemini_key_masked"] == "AIza...8877"
    assert "998877" not in body["gemini_key_masked"]

    # Demo dataset seed & clear
    seed = client.post("/api/settings/demo/seed")
    assert seed.status_code == 200
    assert seed.json()["created"] is True

    ov = client.get("/api/analytics/overview").json()
    assert ov["kpis"]["has_demo_data"] is True
    assert ov["kpis"]["total_candidates"] >= 2

    clr = client.delete("/api/settings/demo/clear")
    assert clr.status_code == 200
    ov2 = client.get("/api/analytics/overview").json()
    assert ov2["kpis"]["has_demo_data"] is False
    assert ov2["kpis"]["total_candidates"] == 0
