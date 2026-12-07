"""Extra input-validation tests (reviewer findings #5-#7), beyond A1-A8."""

import pytest
from fastapi.testclient import TestClient

from sensor_api import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clear_store():
    main.reset()


def post_json(body):
    return client.post("/readings", json=body)


@pytest.mark.parametrize(
    "body",
    [
        {"sensor_id": "t1", "value": "21.5", "unit": "C"},  # number as string
        {"sensor_id": "t1", "value": True, "unit": "C"},  # bool
        {"sensor_id": "   ", "value": 1, "unit": "C"},  # blank id
        {"sensor_id": "a\nb", "value": 1, "unit": "C"},  # control character
        {"sensor_id": "", "value": 1, "unit": "C"},  # empty id
        {"sensor_id": "x" * 21, "value": 1, "unit": "C"},  # 21 characters
        {"sensor_id": "t1", "value": 1000.01, "unit": "C"},  # just over the limit
        {"sensor_id": "t1", "value": 1, "unit": "C", "extra": 1},  # unknown field
    ],
)
def test_invalid_input_returns_422(body):
    assert post_json(body).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"sensor_id": "x" * 20, "value": 1000, "unit": "V"},  # max length, max value
        {"sensor_id": "a", "value": -1000, "unit": "%"},  # min length, min value
        {"sensor_id": "room 1", "value": 7, "unit": "C"},  # inner space, int value
    ],
)
def test_boundary_input_is_accepted(body):
    assert post_json(body).status_code == 201


def test_query_and_path_sensor_id_length_limited():
    assert client.get("/readings", params={"sensor_id": "x" * 21}).status_code == 422
    assert client.get("/stats/" + "x" * 21).status_code == 422


def test_dashboard_sends_security_headers():
    r = client.get("/")
    assert r.status_code == 200
    assert "script-src" not in r.headers["content-security-policy"]
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["content-type"].startswith("text/html")
