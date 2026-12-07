"""Sensor API: see SPEC.md (R1-R5). Readings are kept in memory."""

import html
import threading
from collections import deque
from itertools import islice
from typing import Literal

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Sensor API")


class ReadingIn(BaseModel):
    # Unknown fields are rejected instead of silently dropped.
    model_config = ConfigDict(extra="forbid")

    # 1-20 characters, not only spaces, and no control characters (newlines etc.).
    sensor_id: str = Field(
        min_length=1, max_length=20, pattern=r"^[^\x00-\x1f\x7f]*[^\s\x00-\x1f\x7f][^\x00-\x1f\x7f]*$"
    )
    # strict: a JSON number only, so "21.5" (string) and true (bool) return 422.
    value: float = Field(ge=-1000, le=1000, allow_inf_nan=False, strict=True)
    unit: Literal["C", "%", "V"]


class Reading(ReadingIn):
    id: int


# Bounded store: once full, the oldest reading is dropped, so memory can't
# grow without limit. Ids keep counting up and are never reused.
MAX_READINGS = 10_000
readings: deque[Reading] = deque(maxlen=MAX_READINGS)
_next_id = 1
_lock = threading.Lock()  # endpoints run in a threadpool; keep ids unique


def reset() -> None:
    """Empty the store and restart ids at 1 (used by tests)."""
    global _next_id
    with _lock:
        readings.clear()
        _next_id = 1


@app.post("/readings", status_code=201, response_model=Reading)
def create_reading(body: ReadingIn) -> Reading:
    global _next_id
    with _lock:
        reading = Reading(id=_next_id, **body.model_dump())
        _next_id += 1
        readings.append(reading)
    return reading


@app.get("/readings", response_model=list[Reading])
def list_readings(
    sensor_id: str | None = Query(default=None, min_length=1, max_length=20),
) -> list[Reading]:
    if sensor_id is None:
        return list(readings)
    return [r for r in readings if r.sensor_id == sensor_id]


@app.get("/stats/{sensor_id}")
def stats(sensor_id: str = Path(min_length=1, max_length=20)) -> dict:
    values = [r.value for r in readings if r.sensor_id == sensor_id]
    if not values:
        raise HTTPException(status_code=404, detail="Unknown sensor")
    return {
        "sensor_id": sensor_id,
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "mean": round(sum(values) / len(values), 2),
    }


def e(x: object) -> str:
    """The only way data enters the dashboard HTML: always escaped."""
    return html.escape(str(x), quote=True)


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    rows = "\n".join(
        f"<tr><td>{e(r.id)}</td><td>{e(r.sensor_id)}</td>"
        f"<td>{e(r.value)}</td><td>{e(r.unit)}</td></tr>"
        for r in islice(reversed(readings), 10)
    )
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="5">
<title>Sensor dashboard</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #ccc; padding: .3rem .8rem; text-align: left; }}
</style>
</head>
<body>
<h1>Last 10 readings</h1>
<table>
<thead><tr><th>ID</th><th>Sensor</th><th>Value</th><th>Unit</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>"""
    return HTMLResponse(page, headers=DASHBOARD_HEADERS)


# Defence in depth on top of escaping: no scripts at all may run on the
# dashboard, the browser must not guess content types, and the page can't
# be framed by other sites.
DASHBOARD_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}
