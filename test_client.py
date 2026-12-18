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
