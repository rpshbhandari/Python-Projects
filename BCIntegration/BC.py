import http.client
import json
import logging
import re
import socket
import ssl
from base64 import b64encode
from urllib.parse import quote, urlencode, urlsplit

import config

logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])

TIMEOUT_SECONDS = 30


class BusinessCentral:
    def __init__(self, base_url: str, path: str, auth: tuple[str, str], param: dict[str, str] | str = "") -> None:
        """
        Initialize the BusinessCentral instance.

        :param base_url: The base URL of the Business Central instance.
        :param path: The API path to access.
        :param auth: A tuple containing the username and password.
        :param param: Query parameters, as a dictionary or a query string.
        """
        self.base_url: str = base_url.rstrip("/")
        self.path: str = path
        self.auth: tuple[str, str] = auth
        self.param: dict[str, str] | str = param

        url = urlsplit(self.base_url)
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError(f"Base URL must start with http:// or https://: {base_url!r}")
        self.use_tls: bool = url.scheme == "https"
        self.host: str = url.hostname
        self.port: int = url.port or (443 if self.use_tls else 80)
        self.host_port: str = url.netloc.rpartition("@")[2]

    def get_auth(self, auth: tuple[str, str]) -> str:
        """
        Generate the base64 encoded authentication string.

        :param auth: A tuple containing the username and password.
        :return: The base64 encoded authentication string.
        """
        auth_str: str = f"{auth[0]}:{auth[1]}"
        return b64encode(auth_str.encode()).decode()

    def get_target(self) -> str:
        """
        Build the request target: the escaped path and the query string.

        Company names usually contain spaces, which are not allowed in a request line.
        """
        target: str = quote(self.path, safe="/%()',=$:@")
        if isinstance(self.param, dict):
            query = urlencode(self.param, quote_via=quote, safe="$'(),")
        else:
            query = quote(self.param, safe="%()',=$&:/@+")
        return f"{target}?{query}" if query else target

    def _connect(self) -> socket.socket:
        """Open the connection, checking the server's certificate when the URL is https."""
        sock = socket.create_connection((self.host, self.port), timeout=TIMEOUT_SECONDS)
        if not self.use_tls:
            return sock
        try:
            return ssl.create_default_context().wrap_socket(sock, server_hostname=self.host)
        except Exception:
            sock.close()
            raise

    def get_data(self) -> str:
        """
        Retrieve data from the Business Central instance.

        :return: The cleaned JSON string.
        """
        try:
            target: str = self.get_target()
            request: str = (
                f"GET {target} HTTP/1.1\r\n"
                f"Authorization: Basic {self.get_auth(self.auth)}\r\n"
                f"Host: {self.host_port}\r\n"
                f"User-Agent: BCIntegration\r\n"
                f"Accept: application/json\r\n"
                f"Accept-Encoding: identity\r\n"
                f"Connection: close\r\n\r\n"
            )
            # Never log the request itself: it carries the password.
            logging.info(f"GET {self.base_url}{target}")

            with self._connect() as s:
                s.sendall(request.encode())

                # http.client reads the status line, headers and chunked bodies.
                response = http.client.HTTPResponse(s, method="GET")
                response.begin()
                body: str = response.read().decode("utf-8-sig")

            logging.info(f"Response status: {response.status}")
            if response.status != 200:
                raise RuntimeError(f"HTTP {response.status} {response.reason}: {body[:500]}")
            return self.clean_data(body)

        except Exception as e:
            logging.error(f"Error retrieving data: {e}")
            raise RuntimeError(f"Error retrieving data: {e}") from e

    @staticmethod
    def clean_data(response_str: str) -> str:
        """
        Clean the response data by extracting the first JSON object.

        :param response_str: The response string to clean.
        :return: The cleaned JSON string.
        """
        json_match = re.search(r'\{.*\}', response_str, re.DOTALL)
        
        if json_match:
            return json_match.group(0)  # Return the matched JSON string
        else:
            logging.error("No JSON object found in the response")
            raise ValueError("No JSON object found in the response")

if __name__ == "__main__":
    
    # Load the environment variables

    BASE_URL = config.BASE_URL
    PATH = config.PATH
    USER = config.USER
    PASSWORD = config.PASSWORD
    PARAMS = config.PARAM


    BC = BusinessCentral(base_url=BASE_URL, path=PATH, auth=(USER, PASSWORD), param=PARAMS)
    try:
        data: str = BC.get_data()
        logging.info(f"Retrieved data: {data}")
        parsed_data = json.loads(data)

        # Pretty print the parsed JSON data
        logging.info(json.dumps(parsed_data, indent=4))
    except RuntimeError as e:
        logging.error(f"Failed to retrieve data: {e}")
