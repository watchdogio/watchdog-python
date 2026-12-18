# Watchdog for Python

[![GitHub v0.1.1](https://img.shields.io/badge/GitHub-v0.1.1-24292f)](https://github.com/watchdogio/watchdog-python/releases/tag/v0.1.1)

A typed, standard-library client for Python apps and command-line tools. The import name is `watchdog_client`.

## Install

[Download the v0.1.1 source](https://github.com/watchdogio/watchdog-python/archive/refs/tags/v0.1.1.zip) or see [Development](#development) for local setup. For current registry availability, check the [release notes](https://github.com/watchdogio/watchdog-python/releases/tag/v0.1.1).

Python 3.9+ with system CA certificates.

```sh
python -m pip install watchdog-tracker
```

## Record a view and an action

Use your public site ID and your own [first-party HTTPS endpoint](https://watchdog.io/docs/first-party#wire-contract-for-any-server). Keep the proxy key on the server. Run these calls only after consent.

```python
from watchdog_client import Event, Tracker

client = Tracker("https://example.org/insights", "wd_YOUR_SITE_ID", timeout=5)
status = client.pageview("/catalog")
status = client.track("SortChanged", "/catalog", {"sort": "price"})
```

`track` and `pageview` return an HTTP status. Invalid fields raise `ValueError` or `TypeError`. Use JSON-compatible mappings for properties. Handle `OSError` and `http.client.HTTPException` at the call site. The timeout applies to socket operations in seconds.

To share one request and receipt time, pass 1–10 events for one visitor to `batch`.

```python
status = client.batch([
    Event("SortChanged", "/catalog", {"sort": "price"}),
    Event("FiltersApplied", "/catalog", {"count": 2}),
])
```

### Async applications

The standard library transport blocks. In an asyncio task, offload it to a worker thread.

```python
import asyncio

async def on_sort() -> int:
    return await asyncio.to_thread(client.track, "SortChanged", "/catalog", {"sort": "price"})
```

For a one-off call, `watchdog_client.send(endpoint, site, name, path, props)` remains available.

## What gets counted

Send one `pageview` per visible screen change. A custom action such as `SortChanged` counts separately and does not extend the five-minute online window. Use stable paths like `/catalog` without queries, fragments or customer IDs. Properties are stored in your archive. Leave personal information out.

Names must be nonblank and fit in 80 UTF-8 bytes. Paths start with `/` and fit in 1,024 bytes. Serialized properties have a 2,048-byte limit. The entire request must fit in 32,768 bytes.

| Result | How to handle it |
| --- | --- |
| 202 | Accepted. Check the screen or action in Real-time. |
| 204 | Dropped. Do not retry. |
| 400 or 413 | Check field names, types and UTF-8 sizes. |
| 403 or 404 | Check your site ID, proxy route, key and origin policy. |
| Other status or transport failure | Delivery is uncertain. Replaying the event can double count it. |

Requests describe the device making the call. Native apps usually omit `Origin`. For strict websites, use a separate app site with relaxed origins. Never fabricate an origin. For server-side forwarding, follow the [proxy rules](https://watchdog.io/docs/first-party) to preserve visitor attribution. See the [collection guide](https://watchdog.io/docs/native-apps) for the wire format.

## Development

Run `python -m unittest` and `python -m build` with the build frontend installed.

## License

[MIT](https://github.com/watchdogio/watchdog-python/blob/v0.1.1/LICENSE) · Copyright 2026 Watchdog.io
