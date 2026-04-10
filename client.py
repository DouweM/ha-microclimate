"""API client for the Microclimate ensemble forecast service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class MicroclimateData:
    """Parsed data from the Microclimate API."""

    current: dict[str, Any]
    hourly: list[dict[str, Any]]
    daily: list[dict[str, Any]]
    accuracy: dict[str, Any] | None
    status: dict[str, Any] | None
    sources: list[dict[str, Any]] | None = None
    ensemble_weights: dict[str, float] | None = None


class MicroclimateClient:
    """Async client for the Microclimate API."""

    def __init__(self, api_url: str) -> None:
        self._api_url = api_url.rstrip("/")
        self._session: httpx.AsyncClient | None = None

    @property
    def api_url(self) -> str:
        """Return the API URL."""
        return self._api_url

    @property
    def unique_id(self) -> str:
        """Return a unique ID based on the API URL."""
        return self._api_url.replace("://", "_").replace("/", "_").replace(":", "_")

    async def _get_session(self) -> httpx.AsyncClient:
        if self._session is None:
            self._session = httpx.AsyncClient(timeout=30.0, verify=False)
        return self._session

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session:
            await self._session.aclose()
            self._session = None

    async def validate(self) -> bool:
        """Validate the API connection."""
        session = await self._get_session()
        resp = await session.get(f"{self._api_url}/api/status")
        resp.raise_for_status()
        return True

    async def fetch_data(self) -> MicroclimateData:
        """Fetch all data from the Microclimate API."""
        session = await self._get_session()

        # Fetch current + hourly + daily in parallel-ish
        current_resp = await session.get(f"{self._api_url}/api/weather/current")
        current_resp.raise_for_status()
        current = current_resp.json()

        hourly_resp = await session.get(f"{self._api_url}/api/weather/hourly")
        hourly_resp.raise_for_status()
        hourly = hourly_resp.json()

        daily_resp = await session.get(f"{self._api_url}/api/weather/daily")
        daily_resp.raise_for_status()
        daily = daily_resp.json()

        # Accuracy and status are optional
        accuracy = None
        try:
            acc_resp = await session.get(f"{self._api_url}/api/accuracy")
            if acc_resp.status_code == 200:
                accuracy = acc_resp.json()
        except httpx.HTTPError:
            pass

        status = None
        try:
            status_resp = await session.get(f"{self._api_url}/api/status")
            if status_resp.status_code == 200:
                status = status_resp.json()
        except httpx.HTTPError:
            pass

        sources = None
        try:
            sources_resp = await session.get(f"{self._api_url}/api/sources")
            if sources_resp.status_code == 200:
                sources = sources_resp.json()
        except httpx.HTTPError:
            pass

        ensemble_weights = None
        try:
            ens_resp = await session.get(f"{self._api_url}/api/weather/ensemble")
            if ens_resp.status_code == 200:
                ensemble_weights = ens_resp.json().get("source_weights")
        except httpx.HTTPError:
            pass

        return MicroclimateData(
            current=current,
            hourly=hourly,
            daily=daily,
            accuracy=accuracy,
            status=status,
            sources=sources,
            ensemble_weights=ensemble_weights,
        )
