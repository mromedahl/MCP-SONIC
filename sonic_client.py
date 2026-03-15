"""
Enterprise SONiC REST API client.

Communicates with the SONiC Management Framework REST API.
The Swagger UI is available at https://<device-ip>/ui
"""

import json
import ssl
import warnings
from typing import Any

import httpx


class SonicClient:
    """HTTP client for the Enterprise SONiC REST API."""

    def __init__(self, host: str, username: str, password: str, verify_ssl: bool = False):
        self.base_url = f"https://{host}/restconf/data"
        self.auth = (username, password)
        self.verify_ssl = verify_ssl
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                auth=self.auth,
                verify=self.verify_ssl,
                headers={
                    "Content-Type": "application/yang-data+json",
                    "Accept": "application/yang-data+json",
                },
                timeout=30.0,
            )
        return self._client

    def get(self, path: str) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self._get_client().get(url)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def put(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self._get_client().put(url, json=data)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def patch(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self._get_client().patch(url, json=data)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def delete(self, path: str) -> None:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self._get_client().delete(url)
        resp.raise_for_status()

    def post(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        resp = self._get_client().post(url, json=data)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
