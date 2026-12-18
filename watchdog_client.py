"""One Watchdog event per HTTPS request."""
import http.client
import json
from urllib.parse import urlsplit


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def send(endpoint, site, name, path, props=None):
    if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in endpoint + name + path):
        raise ValueError("Unexpected control character")
    url = urlsplit(endpoint)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.query or url.fragment or not site.strip()):
        raise ValueError("Invalid configuration")
    if not name.strip() or len(name.encode()) > 80:
        raise ValueError("Invalid event name")
    if not path.startswith("/") or len(path.encode()) > 1024 or "?" in path or "#" in path:
        raise ValueError("Invalid path")
    if props is None:
        props = {}
    if not isinstance(props, dict) or len(_encode(props)) > 2048:
        raise ValueError("Invalid properties")
    body = _encode({"site": site, "events": [{"name": name, "path": path, "props": props}]})
    if len(body) > 32768:
        raise ValueError("Batch too large")

    connection = http.client.HTTPSConnection(url.hostname, url.port, timeout=10)
    try:
        connection.request("POST", url.path or "/", body, {
            "Content-Type": "text/plain;charset=UTF-8",
            "User-Agent": "WatchdogPython/1",
        })
        return connection.getresponse().status
    finally:
        connection.close()
