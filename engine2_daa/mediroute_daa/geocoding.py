"""
MediRoute Engine 2 (DAA): Address geocoding with local JSON cache, known twin-city
landmarks, Hubballi-Dharwad bounding-box checks, and Nominatim fallback.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
import time
from typing import Dict, Optional

import requests

from .schemas import Coordinates

logger = logging.getLogger("mediroute.daa.geocoding")

HUBBALLI_DHARWAD_BBOX = {
    "min_lat": 15.20,
    "max_lat": 15.55,
    "min_lng": 74.90,
    "max_lng": 75.25,
}

# Verified coordinates for the core warehouse and 5 partner pharmacies.
VERIFIED_GROUND_TRUTH_COORDINATES: Dict[str, Dict[str, float]] = {
    "apmc commercial yard, amargol, hubballi": {"lat": 15.3920, "lng": 75.0980},
    "hubballi central warehouse": {"lat": 15.3920, "lng": 75.0980},
    "kims hospital campus, vidyanagar, hubballi": {"lat": 15.3534, "lng": 75.1328},
    "kims lifecare pharmacy": {"lat": 15.3534, "lng": 75.1328},
    "court circle, lamington road, hubballi": {"lat": 15.3647, "lng": 75.1240},
    "lifeline medicos": {"lat": 15.3647, "lng": 75.1240},
    "cbt bus terminal road, durgad bail, hubballi": {"lat": 15.3480, "lng": 75.1415},
    "city health pharma": {"lat": 15.3480, "lng": 75.1415},
    "subhas road, near cbt, dharwad": {"lat": 15.4589, "lng": 75.0078},
    "dharwad central medstore": {"lat": 15.4589, "lng": 75.0078},
    "jubilee circle, station road, dharwad": {"lat": 15.4542, "lng": 75.0125},
    "jubilee circle pharma": {"lat": 15.4542, "lng": 75.0125},
}


class GeocodingError(Exception):
    """Base exception for geocoding lookup failures."""


class GeocodingNotFoundError(GeocodingError):
    """Raised when an address is empty or missing from lookup results."""


class GeocodingAmbiguityError(GeocodingError):
    """Raised when coordinates resolve outside Hubballi-Dharwad service limits."""


class Geocoder:
    """Geocoder with persistent cache and Nominatim rate-limit handling."""

    def __init__(
        self,
        cache_path: Optional[str] = None,
        provider_url: str = "https://nominatim.openstreetmap.org/search",
        user_agent: str = "MediRoute-Logistics-DAA/1.0",
        rate_limit_delay_sec: float = 1.0,
    ):
        self.provider_url = provider_url
        self.user_agent = user_agent
        self.rate_limit_delay_sec = rate_limit_delay_sec
        self.last_request_time = 0.0

        if cache_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            cache_path = os.path.join(base_dir, "data", "geocoding_cache.json")

        self.cache_path = cache_path
        self.memory_cache: Dict[str, Dict] = {}
        self._load_cache()

    @staticmethod
    def _normalize_key(text: str) -> str:
        return " ".join(text.lower().replace(",", " ").replace("-", " ").split())

    def _load_cache(self) -> None:
        if not os.path.exists(self.cache_path):
            return
        try:
            with open(self.cache_path, "r", encoding="utf-8") as handle:
                self.memory_cache = json.load(handle)
        except Exception as exc:
            logger.warning("Could not load geocoding cache (%s). Starting empty.", exc)
            self.memory_cache = {}

    def _save_cache(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            with open(self.cache_path, "w", encoding="utf-8") as handle:
                json.dump(self.memory_cache, handle, indent=2)
        except Exception as exc:
            logger.warning("Could not save geocoding cache: %s", exc)

    @staticmethod
    def _is_within_operating_bounds(lat: float, lng: float) -> bool:
        return (
            HUBBALLI_DHARWAD_BBOX["min_lat"] <= lat <= HUBBALLI_DHARWAD_BBOX["max_lat"]
            and HUBBALLI_DHARWAD_BBOX["min_lng"] <= lng <= HUBBALLI_DHARWAD_BBOX["max_lng"]
        )

    def _cache_and_build(self, norm_key: str, address: str, lat: float, lng: float) -> Coordinates:
        now_iso = datetime.now(timezone.utc).isoformat()
        self.memory_cache[norm_key] = {
            "lat": lat,
            "lng": lng,
            "address": address,
            "verified": True,
            "geocoded_at": now_iso,
        }
        self._save_cache()
        return Coordinates(lat=lat, lng=lng, address=address, verified=True, geocoded_at=now_iso)

    def _wait_for_rate_limit(self) -> None:
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay_sec:
            time.sleep(self.rate_limit_delay_sec - elapsed)

    def geocode(self, address: str, strict_bounds: bool = True) -> Coordinates:
        """Resolves an address via local cache, verified landmarks, or Nominatim."""
        if not address or not address.strip():
            raise GeocodingNotFoundError("Cannot geocode empty address string.")

        clean_addr = address.strip()
        norm_key = self._normalize_key(clean_addr)

        if norm_key in self.memory_cache:
            entry = self.memory_cache[norm_key]
            return Coordinates(
                lat=entry["lat"],
                lng=entry["lng"],
                address=clean_addr,
                verified=entry.get("verified", True),
                geocoded_at=entry.get("geocoded_at"),
            )

        for known_key, coords in VERIFIED_GROUND_TRUTH_COORDINATES.items():
            if known_key in norm_key or norm_key in known_key:
                return self._cache_and_build(norm_key, clean_addr, coords["lat"], coords["lng"])

        self._wait_for_rate_limit()

        try:
            self.last_request_time = time.time()
            resp = requests.get(
                self.provider_url,
                params={"q": clean_addr, "format": "json", "limit": 1, "countrycodes": "in"},
                headers={"User-Agent": self.user_agent},
                timeout=6.0,
            )
            resp.raise_for_status()
            results = resp.json()

            if not results:
                raise GeocodingNotFoundError(f"Address not found by geocoding service: '{clean_addr}'")

            lat = float(results[0]["lat"])
            lng = float(results[0]["lon"])

            if strict_bounds and not self._is_within_operating_bounds(lat, lng):
                raise GeocodingAmbiguityError(
                    f"Address '{clean_addr}' resolved outside operating area (Lat: {lat}, Lng: {lng})."
                )

            return self._cache_and_build(norm_key, clean_addr, lat, lng)
        except requests.exceptions.RequestException as exc:
            logger.error("Geocoding HTTP failure for '%s': %s", clean_addr, exc)
            raise GeocodingError(f"Geocoding provider connection failure: {exc}") from exc
