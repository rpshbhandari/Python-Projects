import http.client
import os
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import src.socket_manager as socket_manager
from src.request import BadRequest, HttpRequest
from src.request_handler import RequestHandler
from src.response import HttpResponse


class QuietLogger:
    def __init__(self, name):
        pass

    def info(self, message):
        pass

    warning = error = info


class ServerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = os.path.join(folder.name, "public")
        os.makedirs(self.root)
        os.makedirs(self.root + "-secret")
        self.write("index.html", b"<h1>home</h1>")
        self.write("with space.txt", b"spaced")
        self.big = os.urandom(3_000_000)
        self.write("big.bin", self.big)
        self.write("../secret.txt", b"secret")
        self.write("../public-secret/x.txt", b"secret")
        os.symlink(os.path.join(folder.name, "secret.txt"), os.path.join(self.root, "link.txt"))

        handler = RequestHandler(self.root)
        handler.register_route("/echo", lambda request: HttpResponse.text(request.data))
        handler.register_route("/broken", lambda request: 1 / 0)
        with patch.object(socket_manager, "Logger", QuietLogger):
            self.manager = socket_manager.SocketManager(handler, port=0)
        self.assertTrue(self.manager.initialize())
        self.port = self.manager.server_socket.getsockname()[1]
        thread = threading.Thread(target=self.manager.start)
        thread.start()

        def stop():
            self.manager.running = False
            thread.join()
            self.manager.shutdown()
        self.addCleanup(stop)

    def write(self, name, content):
        with open(os.path.join(self.root, name), "wb") as f:
            f.write(content)

    def request(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request(method, path, body)
        response = connection.getresponse()
        content = response.read()
        connection.close()
        return response, content

    def raw(self, *parts):
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as s:
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for part in parts:
                s.sendall(part)
                threading.Event().wait(0.05)
            received = b""
            while data := s.recv(4096):
                received += data
            return received

    def test_serves_files(self):
        response, content = self.request("GET", "/")
        self.assertEqual((response.status, content), (200, b"<h1>home</h1>"))
        self.assertEqual(response.getheader("Content-Type"), "text/html")
        self.assertEqual(self.request("GET", "/with%20space.txt?x=1")[1], b"spaced")
        self.assertEqual(self.request("GET", "/big.bin")[1], self.big)
        self.assertEqual(self.request("GET", "/nothing")[0].status, 404)

    def test_files_outside_the_root_are_not_served(self):
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt",
                     "/../public-secret/x.txt", "/link.txt", "/index.html%00"):
            response, content = self.request("GET", path)
            self.assertEqual(response.status, 404, path)
            self.assertNotIn(b"secret", content)

    def test_methods(self):
        response, content = self.request("HEAD", "/")
        self.assertEqual((response.status, response.getheader("Content-Length"), content), (200, "13", b""))
        self.assertEqual(self.request("POST", "/", b"x")[0].status, 405)

    def test_request_in_pieces(self):
        reply = self.raw(b"POST /echo HT", b"TP/1.1\r\nContent-Le", b"ngth: 5\r\n\r\nhe", b"llo")
        self.assertTrue(reply.startswith(b"HTTP/1.1 200 OK"))
        self.assertTrue(reply.endswith(b"hello"))

    def test_errors_get_an_answer(self):
        self.assertIn(b" 400 ", self.raw(b"garbage\r\n\r\n"))
        self.assertIn(b" 400 ", self.raw(b"GET / HTTP/1.1\r\nContent-Length: x\r\n\r\n"))
        self.assertIn(b" 413 ", self.raw(b"POST / HTTP/1.1\r\nContent-Length: 99999999\r\n\r\n"))
        self.assertEqual(self.request("GET", "/broken")[0].status, 500)
        self.assertEqual(self.request("GET", "/")[0].status, 200)


class ParseTest(unittest.TestCase):
    def test_headers_and_body(self):
        request = HttpRequest.create_http_request(b"POST /a HTTP/1.1\r\nHost: x:80\r\n\r\none\n\ntwo")
        self.assertEqual((request.method, request.path), ("POST", "/a"))
        self.assertEqual(request.headers, {"Host": "x:80"})
        self.assertEqual(request.data, "one\n\ntwo")

    def test_bad_requests(self):
        for raw in (b"", b"GET /", b"GET / HTTP/1.1\r\nno colon\r\n\r\n"):
            with self.assertRaises(BadRequest):
                HttpRequest.create_http_request(raw)


if __name__ == "__main__":
    unittest.main()
