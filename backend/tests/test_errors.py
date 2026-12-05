from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.api.errors import AppError
from app.main import create_app


class Item(BaseModel):
    name: str
    qty: int


def make_client() -> TestClient:
    app = create_app()

    @app.get("/_boom_app")
    def boom_app():
        raise AppError("document_not_found", "No such document", 404)

    @app.get("/_boom_unhandled")
    def boom_unhandled():
        raise RuntimeError("db password is hunter2")

    @app.post("/_items")
    def create_item(item: Item):
        return item

    # raise_server_exceptions=False so the 500 handler runs like in production
    return TestClient(app, raise_server_exceptions=False)


def test_unknown_route_uses_error_schema():
    res = make_client().get("/nope")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "not_found"


def test_app_error_maps_code_message_status():
    res = make_client().get("/_boom_app")
    assert res.status_code == 404
    err = res.json()["error"]
    assert (err["code"], err["message"]) == ("document_not_found", "No such document")
    assert len(err["request_id"]) == 32  # added by the request-ID middleware


def test_validation_error_lists_fields():
    res = make_client().post("/_items", json={"name": "x", "qty": "abc"})
    assert res.status_code == 422
    err = res.json()["error"]
    assert err["code"] == "validation_error"
    assert err["details"][0]["field"] == "body.qty"


def test_unhandled_error_hides_internals():
    res = make_client().get("/_boom_unhandled")
    assert res.status_code == 500
    assert res.json()["error"]["code"] == "internal_error"
    assert "hunter2" not in res.text
