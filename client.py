"""API client for the Microclimate ensemble forecast service."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

_LOGGER = logging.getLogger(__name__)

# Per-request timeout for best-effort endpoints. Some (notably /api/accuracy on
# 1y data) can take minutes when the cache is cold. We don't want those to
# block our entire update cycle.
_BEST_EFFORT_TIMEOUT_S = 15.0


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
    air: dict[str, Any] | None = None
    roof: dict[str, Any] | None = None
    alerts: dict[str, Any] | None = None
    official: dict[str, Any] | None = None
    lightning: dict[str, Any] | None = None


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

    async def _get_json(self, path: str, *, timeout: float | None = None) -> Any | None:
        """Fetch JSON from a path, returning None on error or timeout."""
        try:
            session = await self._get_session()
            resp = await session.get(f"{self._api_url}{path}", timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
        except (httpx.HTTPError, httpx.TimeoutException) as err:
            _LOGGER.debug("Failed to fetch %s: %s", path, err)
        return None

    async def fetch_data(self) -> MicroclimateData:
        """Fetch all data from the Microclimate API.

        Only current conditions are required; everything else degrades gracefully
        so the integration stays available during calibration or slow responses.
        Best-effort endpoints are fetched in parallel with a short per-request
        timeout — a single slow endpoint (e.g. /api/accuracy on cold cache)
        will not block the whole cycle.
        """
        session = await self._get_session()

        # Current conditions — required, blocking
        current_resp = await session.get(f"{self._api_url}/api/weather/current")
        current_resp.raise_for_status()
        current = current_resp.json()

        # Everything else is best-effort — fetch concurrently with a timeout
        hourly_t, daily_t, accuracy_t, status_t, sources_t, nowcast_t, ensemble_t, air_t, roof_t, alerts_t, official_t, lightning_t = await asyncio.gather(
            self._get_json("/api/weather/hourly", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/weather/daily", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/accuracy", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/status", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/sources", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/weather/nowcast", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/weather/ensemble", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/air", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/roof", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/alerts", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/official", timeout=_BEST_EFFORT_TIMEOUT_S),
            self._get_json("/api/lightning", timeout=_BEST_EFFORT_TIMEOUT_S),
        )

        ensemble_weights = ensemble_t.get("source_weights") if ensemble_t else None

        return MicroclimateData(
            current=current,
            hourly=hourly_t or [],
            daily=daily_t or [],
            accuracy=accuracy_t,
            status=status_t,
            sources=sources_t,
            ensemble_weights=ensemble_weights,
            nowcast=nowcast_t,
            air=air_t,
            roof=roof_t,
            alerts=alerts_t,
            official=official_t,
            lightning=lightning_t,
        )
