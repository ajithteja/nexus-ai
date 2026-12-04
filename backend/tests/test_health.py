from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app


def make_client(settings: Settings) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


def test_health_ok_and_reports_providers_without_leaking_keys():
    settings = Settings(_env_file=None, groq_api_key="gsk_super_secret")
    res = make_client(settings).get("/health")

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["providers_configured"]["groq"] is True
    assert body["providers_configured"]["gemini"] is False
    assert "gsk_super_secret" not in res.text


def test_secret_not_in_repr():
    settings = Settings(_env_file=None, groq_api_key="gsk_super_secret")
    assert "gsk_super_secret" not in repr(settings)
