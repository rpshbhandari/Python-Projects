import socket
import selectors
import time
from src.request import BadRequest, HttpRequest
from src.response import HttpResponse
from src.utils.logger import Logger


MAX_REQUEST_SIZE = 1024 * 1024  # 1 MB


class RequestTooLarge(Exception):
    """The request is larger than MAX_REQUEST_SIZE."""


class SocketManager:
    def __init__(self, request_handler, host="127.0.0.1", port=8080, backlog=5, connection_timeout=30):
        self.request_handler = request_handler
        self.host = host
        self.port = port
        self.backlog = backlog
        self.server_socket = None
        self.selector = selectors.DefaultSelector()
        self.logger = Logger("socket_manager")
        self.running = False

        # New attributes for improved selector usage
        self.connection_timeout = connection_timeout  # Timeout in seconds
        self.client_last_activity = {}  # Track when clients were last active
        self.incoming_data = {}  # Bytes received so far, per client
        self.outgoing_data = {}  # Bytes still to be sent, per client

    def initialize(self):
        """Create and configure the server socket."""
        try:
            # Create an IPv4 TCP socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            # Set socket options
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            # Bind the socket to the host and port
            self.server_socket.bind((self.host, self.port))

            # Start listening for connections
            self.server_socket.listen(self.backlog)

            # Set to non-blocking mode
            self.server_socket.setblocking(False)

            # Register the server socket with the selector
            self.selector.register(
                self.server_socket, selectors.EVENT_READ, self._accept_connection
            )

            self.logger.info(f"Socket initialized on {self.host}:{self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Socket initialization failed: {e}")
            return False

    def start(self):
        """Start the socket manager's main event loop."""
        self.running = True
        last_cleanup_time = time.time()

        # Main server loop
        while self.running:
            # Wait for I/O events with a short timeout
            events = self.selector.select(timeout=1)

            # Process any events
            for key, mask in events:
                callback = key.data
                callback(key.fileobj, mask)

            # Periodically clean up idle connections (every 5 seconds)
            current_time = time.time()
            if current_time - last_cleanup_time > 5:
                self._cleanup_idle_connections()
                last_cleanup_time = current_time

    def _accept_connection(self, server_socket, mask):
        """Accept a new connection from a client."""
        client_socket, addr = server_socket.accept()
        self.logger.info(f"Accepted connection from {addr[0]}:{addr[1]}")

        # Set client socket to non-blocking
        client_socket.setblocking(False)

        # Track the client's last activity time
        self.client_last_activity[client_socket] = time.time()
        self.incoming_data[client_socket] = b""

        # Register client socket with the selector for READ events initially
        self.selector.register(
            client_socket, selectors.EVENT_READ, self._handle_client_io
        )

        return client_socket, addr

    def _close_connection(self, client_socket):
        """Close a client connection and clean up related resources."""
        try:
            # Unregister from the selector
            self.selector.unregister(client_socket)

            # Clean up related data structures
            self.client_last_activity.pop(client_socket, None)
            self.incoming_data.pop(client_socket, None)
            self.outgoing_data.pop(client_socket, None)
        except Exception as e:
            self.logger.error(f"Error during connection cleanup: {e}")

        # Close the socket
        try:
            client_socket.close()
        except Exception as e:
            self.logger.error(f"Error closing socket: {e}")

    def _handle_client_io(self, sock, mask):
        """Read the request, or continue sending the response."""
        try:
            # Update the client's last activity time
            self.client_last_activity[sock] = time.time()

            if mask & selectors.EVENT_READ:
                self._read_request(sock)
            else:
                self._write_response(sock)
        except Exception as e:
            self.logger.error(f"Error handling client: {e}")
            self._close_connection(sock)

    def _read_request(self, sock):
        """Collect data until the request is complete, then prepare the response."""
        data = sock.recv(4096)
        if not data:
            # No data means client closed connection
            self.logger.info("Client disconnected")
            self._close_connection(sock)
            return

        self.incoming_data[sock] += data
        head_only = False
        try:
            if not self._is_complete(self.incoming_data[sock]):
                return
            request = HttpRequest.create_http_request(self.incoming_data[sock])
            head_only = request.method == "HEAD"
            response = self.request_handler.handle_request(request)
        except RequestTooLarge:
            response = HttpResponse(413).with_text("413 Content Too Large")
        except BadRequest as e:
            self.logger.warning(f"Bad request: {e}")
            response = HttpResponse(400).with_text("400 Bad Request")

        response_data = response.build()
        if isinstance(response_data, str):
            response_data = response_data.encode("utf-8")
        if head_only:
            response_data = response_data.partition(b"\r\n\r\n")[0] + b"\r\n\r\n"

        # From here on we only wait until the socket can take the response
        self.outgoing_data[sock] = response_data
        self.selector.modify(sock, selectors.EVENT_WRITE, self._handle_client_io)

    @staticmethod
    def _is_complete(data):
        """Check whether the headers and the whole body have arrived."""
        if len(data) > MAX_REQUEST_SIZE:
            raise RequestTooLarge()

        head, separator, body = data.partition(b"\r\n\r\n")
        if not separator:
            return False

        for line in head.split(b"\r\n")[1:]:
            name, _, value = line.partition(b":")
            if name.strip().lower() == b"content-length":
                if not value.strip().isdigit():
                    raise BadRequest("Invalid Content-Length")
                length = int(value)
                if length > MAX_REQUEST_SIZE:
                    raise RequestTooLarge()
                return len(body) >= length
        return True

    def _write_response(self, sock):
        """Send as much as the socket takes. Close the connection after the last byte."""
        sent = sock.send(self.outgoing_data[sock])
        self.outgoing_data[sock] = self.outgoing_data[sock][sent:]
        if not self.outgoing_data[sock]:
            # Every response says "Connection: close"
            self._close_connection(sock)

    def _cleanup_idle_connections(self):
        """Close connections that have been idle for too long."""
        current_time = time.time()

        # Create a list of sockets to check (copy to avoid modification during iteration)
        sockets_to_check = list(self.client_last_activity.keys())

        for sock in sockets_to_check:
            # Skip the server socket
            if sock == self.server_socket:
                continue

            last_activity_time = self.client_last_activity.get(sock)
            if (
                last_activity_time
                and (current_time - last_activity_time) > self.connection_timeout
            ):
                self.logger.info(
                    f"Closing idle connection (inactive for {self.connection_timeout}s)"
                )
                self._close_connection(sock)

    def shutdown(self):
        """Clean shutdown of the socket manager."""
        self.running = False

        # Close all client connections
        for sock in list(self.client_last_activity.keys()):
            if sock != self.server_socket:
                self.logger.info("Closing client connection during shutdown")
                self._close_connection(sock)

        # Close the server socket
        if self.server_socket:
            try:
                self.selector.unregister(self.server_socket)
            except Exception:
                pass
            self.server_socket.close()
            self.server_socket = None

        # Close the selector
        self.selector.close()

        self.logger.info("Socket manager shutdown completed")
