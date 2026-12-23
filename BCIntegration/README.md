# Business Central Integration

Python clients for Microsoft Dynamics 365 Business Central's OData web services.

- `BC.py` fetches data over a raw socket with basic authentication.
- `record.py` wraps an API endpoint with filters, ordering, paging, and create, update and delete.
- `test.py` makes the same request as `BC.py` with `requests`.

## Configure

`config.py` reads the connection from the environment:

| Variable | Example |
| --- | --- |
| `BC_BASE_URL` | `http://localhost:7048`; use `https://` for anything but your own machine |
| `BC_PATH` | `/bc210/ODataV4/Company('CRONUS International Ltd.')/webservices/` |
| `BC_USER`, `BC_PASSWORD` | A Business Central user with web service access |
| `BC_PARAM` | Optional query string, such as `$top=5` |

```bash
pip install -r requirements.txt
python BC.py
```

## Use `Record`

```python
from record import Record

customers = Record("https://.../api/v2.0/companies(<id>)", access_token, "customers")
customers.setRange("number", "10000")          # text goes in as text
customers.setRange("balanceDue", 500, "gt")    # numbers, dates and booleans as Python values
customers.setPagination(top=10)
print(customers.get_records())
```

Updates and deletes overwrite whatever is there. Pass the record's `@odata.etag` as `etag=` to be refused instead when someone else changed it first.

## Test

The tests use a local stand-in server and mocks, never a real Business Central.

```bash
python -m unittest test_bc.py
```
