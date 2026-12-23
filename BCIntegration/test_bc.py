import json
import threading
import unittest
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import Mock, patch

import requests

from BC import BusinessCentral
from record import Record

PATH = "/bc/ODataV4/Company('CRONUS International Ltd.')/Customers"


class FakeBusinessCentral(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    status = 200
    seen = []

    def do_GET(self):
        self.seen.append((self.path, dict(self.headers)))
        body = json.dumps({"value": [{"Name": "काठमाडौँ"}]}, ensure_ascii=False).encode()
        self.send_response(self.status)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        # Split inside a character, as a real server may.
        for part in (body[:25], body[25:]):
            self.wfile.write(b"%x\r\n%s\r\n" % (len(part), part))
        self.wfile.write(b"0\r\n\r\n")

    def log_message(self, *args):
        pass


class BusinessCentralTest(unittest.TestCase):
    def setUp(self):
        FakeBusinessCentral.seen = []
        FakeBusinessCentral.status = 200
        self.server = HTTPServer(("127.0.0.1", 0), FakeBusinessCentral)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_reads_a_chunked_response(self):
        bc = BusinessCentral(self.url, PATH, ("user", "secret"), {"$top": "5"})
        self.assertEqual(json.loads(bc.get_data())["value"][0]["Name"], "काठमाडौँ")
        path, headers = FakeBusinessCentral.seen[0]
        self.assertEqual(path, "/bc/ODataV4/Company('CRONUS%20International%20Ltd.')/Customers?$top=5")
        self.assertTrue(headers["Authorization"].startswith("Basic "))

    def test_password_is_not_logged(self):
        bc = BusinessCentral(self.url, PATH, ("user", "secret"))
        with self.assertLogs(level="DEBUG") as logs:
            bc.get_data()
        text = "\n".join(logs.output)
        self.assertNotIn("Authorization", text)
        self.assertNotIn(bc.get_auth(("user", "secret")), text)

    def test_error_status_is_raised(self):
        FakeBusinessCentral.status = 401
        with self.assertLogs(level="ERROR"), self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            BusinessCentral(self.url, PATH, ("user", "wrong")).get_data()

    def test_port_is_optional_and_https_uses_tls(self):
        bc = BusinessCentral("https://bc.example.com", PATH, ("u", "p"))
        self.assertEqual((bc.host, bc.port, bc.use_tls), ("bc.example.com", 443, True))
        with self.assertRaises(ValueError):
            BusinessCentral("bc.example.com:7048", PATH, ("u", "p"))

    def test_query_string_param(self):
        bc = BusinessCentral(self.url, "/x", ("u", "p"), "$filter=No eq '10000'")
        self.assertEqual(bc.get_target(), "/x?$filter=No%20eq%20'10000'")


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.record = Record("https://bc.example.com/api/", "token", "customers")

    def test_query(self):
        self.record.setRange("name", "O'Neil & Sons")
        self.record.setRange("balance", 500, "gt")
        self.record.setRange("blocked", False)
        self.record.setRange("postingDate", date(2026, 1, 31), "le")
        self.record.setOrderBy("name")
        self.record.setPagination(top=0, skip=20)
        self.assertEqual(
            self.record._build_query_params(),
            "?$filter=name%20eq%20'O''Neil%20%26%20Sons'%20and%20balance%20gt%20500"
            "%20and%20blocked%20eq%20false%20and%20postingDate%20le%202026-01-31"
            "&$orderby=name%20asc&$top=0&$skip=20",
        )

    def test_no_query(self):
        self.assertEqual(self.record._build_query_params(), "")

    def test_unknown_operator(self):
        with self.assertRaises(ValueError):
            self.record.setRange("name", "x", "eq 'a' or name")

    @patch("record.requests.patch")
    def test_update_sends_etag_and_accepts_no_content(self, send):
        send.return_value = Mock(ok=True, status_code=204, content=b"")
        self.assertIsNone(self.record.update_record("1", {"name": "x"}))
        self.assertEqual(send.call_args.kwargs["headers"]["If-Match"], "*")
        self.record.update_record("1", {"name": "x"}, etag='W/"abc"')
        self.assertEqual(send.call_args.kwargs["headers"]["If-Match"], 'W/"abc"')

    @patch("record.requests.delete")
    def test_delete(self, send):
        send.return_value = Mock(ok=True, status_code=204)
        self.assertEqual(self.record.delete_record("1"), 204)
        self.assertEqual(send.call_args.kwargs["headers"]["If-Match"], "*")

    @patch("record.requests.get")
    def test_error_is_raised(self, send):
        response = requests.Response()
        response.status_code = 404
        send.return_value = response
        with self.assertLogs("record", "ERROR"), self.assertRaises(requests.HTTPError):
            self.record.get_records()


if __name__ == "__main__":
    unittest.main()
