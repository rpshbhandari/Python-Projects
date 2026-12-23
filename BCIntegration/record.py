import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from urllib.parse import quote
from uuid import UUID

import requests

TIMEOUT_SECONDS = 30
OPERATORS = ("eq", "ne", "gt", "ge", "lt", "le")


def odata_literal(value):
    """Writes a Python value the way OData expects it inside a filter."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        # OData needs a time zone; a datetime without one is taken as local time.
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (int, float, Decimal, UUID)):
        return str(value)
    # Text goes in single quotes, and a quote inside it is doubled.
    return "'" + str(value).replace("'", "''") + "'"


class Record:
    def __init__(self, base_url, api_key, entity_name):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.entity_name = entity_name
        self.filters = []
        self.order_by = None
        self.top = None
        self.skip = None

        self.logger = logging.getLogger(__name__)

    def _headers(self, etag=None):
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        if etag:
            headers['If-Match'] = etag
        return headers

    def setRange(self, field, criteria, operator='eq'):
        """
        Sets a filter for a field based on given criteria and operator.

        The type of the criteria matters: pass numbers, dates and booleans as Python
        values, and codes such as a customer number as text ('10000').
        """
        if operator not in OPERATORS:
            raise ValueError(f"Operator must be one of {', '.join(OPERATORS)}")
        self.filters.append((field, criteria, operator))

    def setOrderBy(self, field, direction='asc'):
        """Sets the order by field and direction."""
        self.order_by = f"{field} {direction}"

    def setPagination(self, top=None, skip=None):
        """Sets pagination parameters."""
        self.top = top
        self.skip = skip

    def _build_filter_query(self):
        """Builds the OData filter query from the set filters."""
        if not self.filters:
            return ""
        filter_query = " and ".join(
            f"{field} {operator} {odata_literal(criteria)}" for field, criteria, operator in self.filters
        )
        return "$filter=" + quote(filter_query, safe="'(),:")

    def _build_query_params(self):
        """Builds the query parameters including filters, pagination, and sorting."""
        params = [self._build_filter_query()]
        if self.order_by:
            params.append(f"$orderby={quote(self.order_by, safe=',')}")
        if self.top is not None:
            params.append(f"$top={int(self.top)}")
        if self.skip is not None:
            params.append(f"$skip={int(self.skip)}")
        query = "&".join(param for param in params if param)
        return f"?{query}" if query else ""

    def _check(self, response, action):
        """Logs and raises when Business Central reports an error."""
        if not response.ok:
            self.logger.error(f"Error {action}: {response.text}")
            response.raise_for_status()

    def get_records(self):
        """Retrieves records based on set filters."""
        url = f"{self.base_url}/{self.entity_name}"
        query_params = self._build_query_params()
        response = requests.get(url + query_params, headers=self._headers(), timeout=TIMEOUT_SECONDS)

        self.logger.info(f"GET {url + query_params}: {response.status_code}")

        self._check(response, "fetching records")

        return response.json()

    def create_record(self, record_data):
        """Creates a new record."""
        url = f"{self.base_url}/{self.entity_name}"
        response = requests.post(url, json=record_data, headers=self._headers(), timeout=TIMEOUT_SECONDS)

        self.logger.info(f"POST {url}: {response.status_code}")

        self._check(response, "creating record")

        return response.json()

    def update_record(self, record_id, record_data, etag='*'):
        """
        Updates an existing record.

        Business Central refuses updates and deletes without an ETag. '*' overwrites
        whatever is there; pass the record's '@odata.etag' to be refused instead when
        someone else has changed it since you read it.
        """
        url = f"{self.base_url}/{self.entity_name}({record_id})"
        response = requests.patch(url, json=record_data, headers=self._headers(etag), timeout=TIMEOUT_SECONDS)

        self.logger.info(f"PATCH {url}: {response.status_code}")

        self._check(response, "updating record")

        # An update may answer 204 No Content, with nothing to parse.
        return response.json() if response.content else None

    def delete_record(self, record_id, etag='*'):
        """Deletes a record. See update_record for etag."""
        url = f"{self.base_url}/{self.entity_name}({record_id})"
        response = requests.delete(url, headers=self._headers(etag), timeout=TIMEOUT_SECONDS)

        self.logger.info(f"DELETE {url}: {response.status_code}")

        self._check(response, "deleting record")

        return response.status_code
