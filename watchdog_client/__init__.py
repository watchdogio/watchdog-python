"""First-party Watchdog events over HTTPS, with no third-party dependencies."""

import http.client
import json
import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional
from urllib.parse import urlsplit

__all__ = ["Event", "Tracker", "send"]


def _encode(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _control(text: str) -> bool:
    return any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in text)


@dataclass(frozen=True)
class Event:
    """One named action or a pageview, with optional JSON properties."""

    name: str
    path: str
    props: Optional[Mapping[str, Any]] = None

    def _fields(self) -> dict[str, Any]:
        if not self.name.strip() or _control(self.name) or len(self.name.encode()) > 80:
            raise ValueError("Invalid event name")
        if (not self.path.startswith("/") or _control(self.path)
                or len(self.path.encode()) > 1024 or set("?#").intersection(self.path)):
            raise ValueError("Invalid event path")
        if self.props is not None and not isinstance(self.props, Mapping):
            raise TypeError("Properties must be a mapping")
        fields = {} if self.props is None else dict(self.props)
        if not all(isinstance(key, str) for key in fields) or len(_encode(fields)) > 2048:
            raise ValueError("Expected string keys and at most 2048 bytes of JSON")
        return {"name": self.name, "path": self.path, "props": fields}


@dataclass(frozen=True)
class Tracker:
    """Reusable configuration. Each call opens and closes one HTTPS connection."""

    endpoint: str
    site: str
    timeout: float = 10.0

    def __post_init__(self) -> None:
        url = urlsplit(self.endpoint)
        if (_control(self.endpoint) or any(c.isspace() for c in self.endpoint)
                or set("?#\\").intersection(self.endpoint) or url.scheme != "https"
                or not url.hostname or url.username is not None or url.port == 0
                or not self.site.strip() or _control(self.site)
                or not math.isfinite(self.timeout) or self.timeout <= 0):
            raise ValueError("Invalid HTTPS endpoint, site or timeout")

    def track(self, name: str, path: str, props: Optional[Mapping[str, Any]] = None) -> int:
        """Send one action. Returns the HTTP status, even on rejection."""
        return self.batch([Event(name, path, props)])

    def pageview(self, path: str) -> int:
        """Record one visible screen change."""
        return self.track("pageview", path)

    def batch(self, events: Iterable[Event]) -> int:
        """Validate an entire batch before sending it. No redirects or retries."""
        items: list[dict[str, Any]] = []
        for event in events:
            if len(items) == 10:
                raise ValueError("A batch holds at most 10 events")
            items.append(event._fields())
        if not items:
            raise ValueError("Empty batch")
        body = _encode({"site": self.site, "events": items})
        if len(body) > 32768:
            raise ValueError("Batch too large")
        url = urlsplit(self.endpoint)
        host = url.hostname
        if host is None:
            raise ValueError("Missing endpoint host")
        connection = http.client.HTTPSConnection(host, url.port, timeout=self.timeout)
        try:
            connection.request("POST", url.path or "/", body, {
                "Content-Type": "text/plain;charset=UTF-8",
                "User-Agent": "WatchdogPython/1",
            })
            return connection.getresponse().status
        finally:
            connection.close()


def send(endpoint: str, site: str, name: str, path: str,
         props: Optional[Mapping[str, Any]] = None) -> int:
    """Send an event without keeping a Tracker instance."""
    return Tracker(endpoint, site).track(name, path, props)
