import socket
import subprocess
import unittest
from unittest.mock import patch

import remove_binding
from clent import build_http_request
from modules import HttpResponse
from server import build_response, receive_http_request


class ResponseTest(unittest.TestCase):
    def test_text(self):
        response = HttpResponse(200, Content_Type="text/plain")
        response.add_body("नमस्ते")
        head, _, body = response.encode().partition(b"\r\n\r\n")
        self.assertTrue(head.startswith(b"HTTP/1.1 200 OK\r\n"))
        self.assertIn(b"Content-Type: text/plain", head)
        self.assertIn(b"Content-Length: %d" % len(body), head)
        self.assertEqual(body.decode(), "नमस्ते")

    def test_binary(self):
        response = HttpResponse(200)
        response.add_body(b"\x89PNG\xff", is_binary=True)
        self.assertEqual(response.get_header("Content-Type"), "application/octet-stream")
        self.assertEqual(response.get_header("Content-Length"), "5")
        self.assertTrue(response.encode().endswith(b"\r\n\r\n\x89PNG\xff"))


class ServerTest(unittest.TestCase):
    def test_client_request_is_complete(self):
        ours, theirs = socket.socketpair()
        with ours, theirs:
            ours.sendall(build_http_request())
            # Raises if the server has to wait for more
            with patch("server.logging.warning", side_effect=AssertionError("timed out")):
                raw = receive_http_request(theirs)
        self.assertTrue(build_response(raw).encode().startswith(b"HTTP/1.1 200 OK"))

    def test_bad_request(self):
        with self.assertLogs(level="WARNING"):
            self.assertTrue(build_response(b"garbage\r\n\r\n").encode().startswith(b"HTTP/1.1 400 "))


class RemoveBindingTest(unittest.TestCase):
    def test_only_listeners_are_stopped(self):
        found = subprocess.CompletedProcess([], 0, stdout="11\n12\n")
        with patch("remove_binding.subprocess.run", return_value=found) as run, \
                patch("remove_binding.os.kill") as kill, patch("builtins.print"):
            self.assertTrue(remove_binding.remove_port_binding(65435))
        self.assertIn("-sTCP:LISTEN", run.call_args.args[0])
        self.assertEqual([call.args[0] for call in kill.call_args_list], [11, 12])


if __name__ == "__main__":
    unittest.main()
