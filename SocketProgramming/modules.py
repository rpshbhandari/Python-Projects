PROTOCOL = "HTTP/1.1"
STATUS_CODES = {
    200: "OK",
    400: "Bad Request",
    404: "Not Found",
    500: "Internal Server Error"
}

DEFAULT_HEADERS = {
    "Content-Type": "text/html; charset=utf-8",
    "Content-Length": "0",
    "Connection": "close",
}


class HttpResponse:
    # Accept many headers dynamically
    def __init__(self, status,**kwargs) -> None:
        """
        Initializes an HttpResponse object.

        Args:
            status: The status code, for example 200.
            kwargs: Headers, with "_" for "-": Content_Type="text/plain".
        """
        self.status_line = f"{PROTOCOL} {status} {STATUS_CODES.get(status, 'Unknown')}\r\n"
        self.headers = DEFAULT_HEADERS.copy()
        self.body = b""
        for key, value in kwargs.items():
            self.headers[key.replace("_", "-")] = value
        

    def add_header(self, key: str, value: str) -> None:
        """
        Adds a header to the HttpResponse object.

        Args:
            key (str): The header key.
            value (str): The header value.
        """
        self.headers[key] = value
    
    def get_header(self, key: str) -> str:
        """
        Retrieves a header value from the HttpResponse object.

        Args:
            key (str): The header key.

        Returns:
            str: The header value.
        """
        return self.headers.get(key, "")
    
    def add_body(self, body: str | bytes, is_binary=False) -> None:
        """
        Adds a body to the HttpResponse object.

        Args:
            body (str | bytes): The body content.
            is_binary (bool): Set to True if the body is binary (e.g., images, files).
        """
        self.body = body.encode('utf-8') if isinstance(body, str) else body
        self.headers['Content-Length'] = str(len(self.body))
        # The default type is HTML, which is wrong for binary data unless the user chose a type
        if is_binary and self.headers['Content-Type'] == DEFAULT_HEADERS['Content-Type']:
            self.headers['Content-Type'] = 'application/octet-stream'
    
    def encode(self) -> bytes:
        """
        Encodes the HttpResponse object into bytes.

        Returns:
            bytes: The encoded response.
        """
        return self._head().encode('utf-8') + self.body
    
    def _head(self) -> str:
        """Returns the status line and the headers."""
        response = self.status_line
        for key, value in self.headers.items():
            response += f"{key}: {value}\r\n"
        return response + "\r\n"  # End of headers

    def __str__(self) -> str:
        """Returns a string representation of the HttpResponse object."""
        return self._head() + self.body.decode('utf-8', errors='replace')

if __name__ == "__main__":
    response = HttpResponse(status= 200, Content_Type="text/html", Server="MyServer")
    response.add_body("<html><body>Hello, World asdasd!</body></html>")
    print(response)
