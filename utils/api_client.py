"""Thin wrapper around requests.Session for the Restful Booker API."""
import logging

import requests

from utils import config

log = logging.getLogger(__name__)


class BookerClient:
    def __init__(self, base_url: str = config.API_BASE_URL, timeout: int = config.API_TIMEOUT_S):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json", "Accept": "application/json"})
        self.token = None

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}{path}"
        response = self.session.request(method, url, timeout=self.timeout, **kwargs)
        log.info("%s %s -> %s (%.0f ms)", method, url, response.status_code,
                 response.elapsed.total_seconds() * 1000)
        return response

    # --- auth -------------------------------------------------------------
    def create_token(self, username: str = "admin", password: str = "password123") -> requests.Response:
        response = self._request("POST", "/auth", json={"username": username, "password": password})
        self.token = response.json().get("token") if response.ok else None
        return response

    def _auth_headers(self) -> dict:
        return {"Cookie": f"token={self.token}"} if self.token else {}

    # --- bookings ---------------------------------------------------------
    def ping(self) -> requests.Response:
        return self._request("GET", "/ping")

    def list_bookings(self, **filters) -> requests.Response:
        return self._request("GET", "/booking", params=filters)

    def get_booking(self, booking_id: int) -> requests.Response:
        return self._request("GET", f"/booking/{booking_id}")

    def create_booking(self, payload: dict) -> requests.Response:
        return self._request("POST", "/booking", json=payload)

    def update_booking(self, booking_id: int, payload: dict) -> requests.Response:
        return self._request("PUT", f"/booking/{booking_id}", json=payload, headers=self._auth_headers())

    def patch_booking(self, booking_id: int, payload: dict) -> requests.Response:
        return self._request("PATCH", f"/booking/{booking_id}", json=payload, headers=self._auth_headers())

    def delete_booking(self, booking_id: int, authenticated: bool = True) -> requests.Response:
        headers = self._auth_headers() if authenticated else {}
        return self._request("DELETE", f"/booking/{booking_id}", headers=headers)
