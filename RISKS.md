# Risks

| Risk | What could go wrong | How it was fixed / would be fixed |
|---|---|---|
| Cross-site scripting (XSS) on the dashboard | A client POSTs a `sensor_id` such as `<script>…</script>`. If the dashboard inserted it as raw HTML, the script would run in every viewer's browser. | **Fixed.** Every value goes through one helper, `e()` (`html.escape(..., quote=True)`), before it enters the page, and user data only goes into table cells. Test A8 checks that `<b>x</b>` is shown as text. As a second layer, the dashboard sends a `Content-Security-Policy` that blocks all scripts, so one missed escape still couldn't run code. `sensor_id` also rejects control characters. |
| Unbounded memory growth | Readings were kept in a list that never shrank. A client sending POSTs in a loop could fill the memory and crash the server, and `GET /readings` responses would grow without limit. | **Fixed.** The store is a `deque(maxlen=10_000)` that drops the oldest readings, checked by `test_store_is_bounded`. **Would add:** paging (`limit`/`offset`) on `GET /readings`. |
| No authentication | Anyone who can reach the server can add fake readings, read all the data, or flood the store. | **Would fix:** require an API key on `POST /readings`, checked by a FastAPI dependency and loaded from an environment variable, never from the code. Run the server only on `127.0.0.1` until then. |
