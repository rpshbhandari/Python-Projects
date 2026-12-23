import socket

HOST = "127.0.0.1"  # The server's hostname or IP address
PORT = 65435  # The port used by the server


def build_http_request() -> bytes:
    """Build a GET request. Every line ends in \\r\\n, and an empty line ends the request."""
    lines = [
        "GET / HTTP/1.1",
        f"Host: {HOST}:{PORT}",
        "User-Agent: SocketProgramming",
        "Accept: text/html",
        "Connection: close",
        "",
        "",
    ]
    return "\r\n".join(lines).encode()


def main() -> None:
    try:
        with socket.create_connection((HOST, PORT), timeout=5) as s:
            s.sendall(build_http_request())

            # One recv may return only a part, so read until the server closes the connection
            data = b""
            while chunk := s.recv(1024):
                data += chunk
    except OSError as exc:
        print(f"Could not reach the server on {HOST}:{PORT}: {exc}")
        return

    print(f"Received {data!r}")


if __name__ == "__main__":
    main()
