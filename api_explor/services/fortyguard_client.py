"""Small, defensive client for the FortyGuard heatmap API."""

import logging
import os
import time
from collections.abc import Mapping, Sequence
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

LOGGER = logging.getLogger(__name__)
BASE_URL = "https://api.fortyguard.com/v1"
REQUEST_TIMEOUT_SECONDS = 60


class FortyGuardClientError(Exception):
    """Base class for expected FortyGuard client failures."""


class FortyGuardUpstreamError(FortyGuardClientError):
    """The FortyGuard service could not satisfy a request."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class FortyGuardResponseError(FortyGuardClientError):
    """FortyGuard responded, but its JSON did not have the expected shape."""


class FortyGuardProcessingFailed(FortyGuardClientError):
    """FortyGuard completed the activity with a failure status."""


class FortyGuardProcessingTimeout(FortyGuardClientError):
    """FortyGuard did not complete the activity before the polling deadline."""


def _api_key() -> str:
    api_key = os.getenv("FORTYGUARD_API_KEY")
    if not api_key:
        raise FortyGuardClientError("FORTYGUARD_API_KEY is not configured.")
    return api_key


def _headers() -> dict[str, str]:
    return {"api-key": _api_key(), "Content-Type": "application/json"}


def _response_json(response: requests.Response, operation: str) -> dict[str, Any]:
    try:
        response.raise_for_status()
    except requests.HTTPError as error:
        try:
            body: Any = response.json()
            upstream_message = body.get("message") if isinstance(body, Mapping) else None
        except ValueError:
            upstream_message = None
        message = upstream_message or f"FortyGuard {operation} returned HTTP {response.status_code}."
        raise FortyGuardUpstreamError(str(message), response.status_code) from error

    try:
        payload = response.json()
    except ValueError as error:
        raise FortyGuardResponseError(
            f"FortyGuard {operation} returned invalid JSON."
        ) from error
    if not isinstance(payload, dict):
        raise FortyGuardResponseError(
            f"FortyGuard {operation} returned a JSON response that is not an object."
        )
    return payload


def _activity_data(payload: Mapping[str, Any], operation: str) -> Mapping[str, Any]:
    data = payload.get("data")
    if not isinstance(data, Mapping):
        raise FortyGuardResponseError(
            f"FortyGuard {operation} response did not contain an object at data."
        )
    return data


def _feature_collection(polygon_aoi: Sequence[Sequence[float]] | Mapping[str, Any]) -> dict[str, Any]:
    """Accept a coordinate ring from /analyze or an already-valid GeoJSON object."""
    if isinstance(polygon_aoi, Mapping):
        return dict(polygon_aoi)
    ring = [list(point) for point in polygon_aoi]
    return {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {},
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        }],
    }


def submit_heatmap(
    polygon_aoi: Sequence[Sequence[float]] | Mapping[str, Any],
    start_date: str,
    start_time: str,
    analytic_type: str = "tcm",
    granularity: int = 100,
    *,
    session: requests.Session | None = None,
) -> str:
    """Submit a heatmap job and return its FortyGuard activity ID."""
    payload = {
        "polygon_aoi": _feature_collection(polygon_aoi),
        "date_time": {"start_date": start_date, "start_time": start_time, "filter_type": 1},
        "granularity": granularity,
        "analytic_type": analytic_type,
    }
    client = session or requests.Session()
    try:
        response = client.post(
            f"{BASE_URL}/heatmap", headers=_headers(), json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        LOGGER.warning("FortyGuard heatmap submission failed: %s", error)
        raise FortyGuardUpstreamError("Unable to reach the FortyGuard heatmap service.") from error

    data = _activity_data(_response_json(response, "heatmap submission"), "heatmap submission")
    activity_id = data.get("activity_id")
    if not isinstance(activity_id, str) or not activity_id.strip():
        raise FortyGuardResponseError(
            "FortyGuard heatmap submission response did not contain data.activity_id."
        )
    LOGGER.info("Submitted FortyGuard heatmap activity %s", activity_id)
    return activity_id


def get_status(activity_id: str, *, session: requests.Session | None = None) -> dict[str, Any]:
    """Fetch one status response for a submitted activity."""
    client = session or requests.Session()
    try:
        response = client.get(
            f"{BASE_URL}/status/{activity_id}", headers=_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        LOGGER.warning("FortyGuard status request for %s failed: %s", activity_id, error)
        raise FortyGuardUpstreamError("Unable to reach the FortyGuard status service.") from error
    return _response_json(response, "status request")


def wait_for_result(
    activity_id: str,
    max_wait_seconds: int = 300,
    poll_interval: int = 10,
    *,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    """Poll until a job completes, fails, or reaches its timeout."""
    client = session or requests.Session()
    deadline = time.monotonic() + max_wait_seconds
    while True:
        response = get_status(activity_id, session=client)
        data = _activity_data(response, "status request")
        raw_status = data.get("status")
        status = str(raw_status or "").strip().lower()
        if status in {"completed", "complete", "succeeded", "success"}:
            result = data.get("result")
            if not isinstance(result, Mapping):
                raise FortyGuardResponseError(
                    "FortyGuard reported a completed activity without an object at data.result."
                )
            return response
        if status in {"failed", "error", "cancelled", "canceled"}:
            raise FortyGuardProcessingFailed(
                f"FortyGuard activity {activity_id} finished with status {raw_status!r}."
            )
        if time.monotonic() >= deadline:
            raise FortyGuardProcessingTimeout(
                f"FortyGuard activity {activity_id} did not finish within {max_wait_seconds} seconds."
            )
        LOGGER.info("FortyGuard activity %s status: %s", activity_id, raw_status or "unknown")
        time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))
