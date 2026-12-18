import json
import unittest
from unittest.mock import patch

from watchdog_client import send


class ClientTest(unittest.TestCase):
    @patch("http.client.HTTPSConnection")
    def test_delivery(self, connect):
        args = ("https://example.org/insights", "wd_demo")
        conn = connect.return_value
        conn.getresponse.return_value.status = 204
        self.assertEqual(send(*args, "Buy", "/shop", {"size": "S"}), 204)
        method, path, body, headers = conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/insights"))
        self.assertEqual(json.loads(body), {"site": "wd_demo", "events": [
            {"name": "Buy", "path": "/shop", "props": {"size": "S"}}]})
        self.assertNotIn("Watchdog-Proxy-Key", headers)
        with self.assertRaises(ValueError):
            send(*args, "é" * 41, "/")
        with self.assertRaises(ValueError):
            send(*args, "pageview", "/?private")
        with self.assertRaises(ValueError):
            send(*args, "Buy", "/", {"a": "x" * 2048})
        conn.request.assert_called_once()
        conn.close.assert_called_once()

    @patch("http.client.HTTPSConnection")
    def test_batch(self, connect):
        from watchdog_client import Tracker, Event
        tracker = Tracker("https://example.org:8443/in", "site", timeout=3)
        view = Event("pageview", "/")
        for events in ([], [view] * 11, [view, Event("Bad", "/?x")]):
            with self.assertRaises(ValueError):
                tracker.batch(events)
        connect.assert_not_called()
        conn = connect.return_value
        conn.getresponse.return_value.status = 202
        self.assertEqual(tracker.batch([view, Event("Buy", "/", {"n": 2})]), 202)
        connect.assert_called_once_with("example.org", 8443, timeout=3)
        self.assertEqual(len(json.loads(conn.request.call_args.args[2])["events"]), 2)
        conn.getresponse.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            tracker.pageview("/")
        self.assertEqual(conn.close.call_count, 2)
        with self.assertRaises(ValueError):
            Tracker("https://user:pass@example.org", "site")
