# Web Server

## A simple web server built from scratch using Python's `socket` library.
This project demonstrates how to create a basic web server that can handle HTTP requests and serve static files.


## Run it

Needs Python 3.13 or newer and nothing else.

```bash
python main.py
```

Open <http://127.0.0.1:9090>. The server sends the files in `public/`; put your own there. It answers one request per connection, and only on your own machine.

- `src/socket_manager.py`: accepts connections and moves bytes in and out with a selector
- `src/request.py`, `src/response.py`: read a request and build a response
- `src/request_handler.py`: finds the file, or calls a function added with `register_route`
- `src/serverfrombase.py`: the same idea on top of Python's own `http.server`, for comparison

## Test

```bash
python -m unittest discover tests
```
