"""API client for the Microclimate ensemble forecast service."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

_LOGGER = logging.getLogger(__name__)


@dataclass
class MicroclimateData:
    """Parsed data from the Microclimate API."""

    current: dict[str, Any]
    hourly: list[dict[str, Any]] = field(default_factory=list)
    daily: list[dict[str, Any]] = field(default_factory=list)
    accuracy: dict[str, Any] | None = None
    status: dict[str, Any] | None = None
    sources: list[dict[str, Any]] | None = None
    ensemble_weights: dict[str, float] | None = None
    nowcast: dict[str, Any] | None = None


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
            self._session = httpx.AsyncClient(timeout=60.0, verify=False)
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

    async def _get_json(self, path: str) -> Any | None:
        """Fetch JSON from a path, returning None on error."""
        try:
            session = await self._get_session()
            resp = await session.get(f"{self._api_url}{path}")
            if resp.status_code == 200:
                return resp.json()
        except (httpx.HTTPError, httpx.TimeoutException):
            _LOGGER.debug("Failed to fetch %s", path)
        return None

    async def fetch_data(self) -> MicroclimateData:
        """Fetch all data from the Microclimate API.

        Only current conditions are required; everything else degrades gracefully
        so the integration stays available during calibration or slow responses.
        """
        session = await self._get_session()

        # Current conditions — required
        current_resp = await session.get(f"{self._api_url}/api/weather/current")
        current_resp.raise_for_status()
        current = current_resp.json()

        # Everything else is best-effort
        hourly = await self._get_json("/api/weather/hourly") or []
        daily = await self._get_json("/api/weather/daily") or []
        accuracy = await self._get_json("/api/accuracy")
        status = await self._get_json("/api/status")
        sources = await self._get_json("/api/sources")
        nowcast = await self._get_json("/api/weather/nowcast")

        ensemble_weights = None
        ens = await self._get_json("/api/weather/ensemble")
        if ens:
            ensemble_weights = ens.get("source_weights")

        return MicroclimateData(
            current=current,
            hourly=hourly,
            daily=daily,
            accuracy=accuracy,
            status=status,
            sources=sources,
            ensemble_weights=ensemble_weights,
            nowcast=nowcast,
        )
