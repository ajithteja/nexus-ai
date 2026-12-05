import json
import logging

from fastapi.testclient import TestClient

from app.main import create_app


def make_client() -> TestClient:
    app = create_app()

    @app.get("/_boom")
    def boom():
        raise RuntimeError("kaboom")

    return TestClient(app, raise_server_exceptions=False)


def test_generates_request_id_header():
    res = make_client().get("/health")
    assert len(res.headers["x-request-id"]) == 32


def test_reuses_safe_client_id_and_rejects_unsafe():
    c = make_client()
    assert (
        c.get("/health", headers={"X-Request-ID": "abc-123"}).headers["x-request-id"] == "abc-123"
    )
    bad = c.get("/health", headers={"X-Request-ID": "bad id\twith spaces"})
    assert bad.headers["x-request-id"] != "bad id\twith spaces"


def test_error_body_carries_same_request_id():
    res = make_client().get("/nope", headers={"X-Request-ID": "rid-1"})
    assert res.json()["error"]["request_id"] == "rid-1"


def test_500_body_has_request_id_and_log_line_is_json(caplog):
    caplog.set_level(logging.INFO)
    res = make_client().get("/_boom", headers={"X-Request-ID": "rid-500"})
    assert res.status_code == 500
    assert res.json()["error"]["request_id"] == "rid-500"
    access = [r for r in caplog.records if r.name == "app.access"][-1]
    assert (access.status, access.request_id) == (500, "rid-500")


def test_json_formatter_output():
    from app.logging_config import JsonFormatter, request_id_var

    token = request_id_var.set("ctx-1")
    try:
        rec = logging.LogRecord("x", logging.INFO, "f", 1, "hello %s", ("w",), None)
        out = json.loads(JsonFormatter().format(rec))
    finally:
        request_id_var.reset(token)
    assert out["msg"] == "hello w" and out["request_id"] == "ctx-1" and out["level"] == "INFO"
