# Sensor API

R1  POST /readings stores {sensor_id, value, unit}. Returns 201 and the
    reading with an id (1, 2, 3...).
R2  sensor_id: 1-20 characters. value: -1000 to 1000. unit: C, % or V.
    Anything else returns 422.
R3  GET /readings returns all readings. GET /readings?sensor_id=X returns
    only sensor X.
R4  GET /stats/{sensor_id} returns count, min, max, mean (2 decimals).
    Unknown sensor returns 404.
R5  GET / is an HTML dashboard: last 10 readings, newest first, refreshes
    every 5 s. Text sent by users is shown as text, never as HTML.

A1  Empty store, POST {t1, 21.5, C} -> 201, id 1, and GET /readings has it.
A2  unit "F" -> 422.
A3  value missing -> 422.
A4  value 5000 -> 422.
A5  After t1 21.5 C, h1 40 %, t1 22.5 C: GET /readings?sensor_id=t1
    -> values [21.5, 22.5].
A6  After t1 20, 22, 27: GET /stats/t1 -> count 3, min 20, max 27, mean 23.0.
A7  GET /stats/nope -> 404.
A8  After sensor_id "<b>x</b>": the dashboard shows the text &lt;b&gt;x&lt;/b&gt;,
    not bold text.
