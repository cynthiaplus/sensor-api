"""One test per acceptance criterion in SPEC.md (A1-A8).

Expected values are copied from SPEC.md, not derived from the code.
"""

import pytest
from fastapi.testclient import TestClient

from sensor_api import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clear_store():
    main.reset()


def post(sensor_id, value, unit):
    return client.post(
        "/readings", json={"sensor_id": sensor_id, "value": value, "unit": unit}
    )


def test_A1_post_to_empty_store_returns_201_id_1_and_is_listed():
    r = post("t1", 21.5, "C")
    assert r.status_code == 201
    assert r.json()["id"] == 1
    listed = client.get("/readings").json()
    assert {"id": 1, "sensor_id": "t1", "value": 21.5, "unit": "C"} in listed


def test_A2_unit_F_returns_422():
    assert post("t1", 21.5, "F").status_code == 422


def test_A3_missing_value_returns_422():
    r = client.post("/readings", json={"sensor_id": "t1", "unit": "C"})
    assert r.status_code == 422


def test_A4_value_5000_returns_422():
    assert post("t1", 5000, "C").status_code == 422


def test_A5_filter_by_sensor_id():
    post("t1", 21.5, "C")
    post("h1", 40, "%")
    post("t1", 22.5, "C")
    r = client.get("/readings", params={"sensor_id": "t1"})
    assert r.status_code == 200
    assert [x["value"] for x in r.json()] == [21.5, 22.5]


def test_A6_stats_count_min_max_mean():
    for v in (20, 22, 27):
        post("t1", v, "C")
    r = client.get("/stats/t1")
    assert r.status_code == 200
    s = r.json()
    assert s["count"] == 3
    assert s["min"] == 20
    assert s["max"] == 27
    assert s["mean"] == 23.0


def test_A7_unknown_sensor_stats_returns_404():
    assert client.get("/stats/nope").status_code == 404


def test_store_is_bounded(monkeypatch):
    # Security fix (reviewer finding #1): the store drops the oldest readings.
    from collections import deque

    monkeypatch.setattr(main, "readings", deque(maxlen=3))
    for v in (1, 2, 3, 4, 5):
        post("t1", v, "C")
    r = client.get("/readings").json()
    assert [x["value"] for x in r] == [3, 4, 5]
    assert [x["id"] for x in r] == [3, 4, 5]


def test_A8_dashboard_shows_html_as_text():
    assert post("<b>x</b>", 1, "V").status_code == 201
    page = client.get("/").text
    assert "&lt;b&gt;x&lt;/b&gt;" in page
    assert "<b>x</b>" not in page
