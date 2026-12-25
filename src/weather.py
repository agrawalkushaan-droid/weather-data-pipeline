"""Fetch current weather from OpenWeatherMap."""

from pathlib import Path

import requests
from dotenv import dotenv_values

CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class WeatherAPIError(RuntimeError):
    """The current weather request could not be completed."""


def fetch_current_weather(city: str, units: str = "metric") -> dict:
    """Return OpenWeatherMap's current weather JSON for a city."""
    city = city.strip()
    if not city:
        raise ValueError("Enter a city name.")
    if units not in {"metric", "imperial", "standard"}:
        raise ValueError("Units must be metric, imperial, or standard.")

    return _get(CURRENT_WEATHER_URL, {"q": city, "units": units})


def _get(url: str, params: dict) -> dict | list:
    api_key = dotenv_values(ENV_FILE).get("OPENWEATHERMAP_API_KEY")
    if not api_key or not api_key.strip():
        raise WeatherAPIError("Set OPENWEATHERMAP_API_KEY in the project .env file.")

    try:
        response = requests.get(
            url,
            params={**params, "appid": api_key.strip()},
            timeout=(5, 15),
            allow_redirects=False,
        )
    except requests.Timeout:
        raise WeatherAPIError("The OpenWeatherMap request timed out.") from None
    except requests.RequestException:
        raise WeatherAPIError("Could not reach OpenWeatherMap.") from None

    if response.status_code == 401:
        raise WeatherAPIError("OpenWeatherMap rejected the API key. Check its activation and access.")
    if response.status_code == 404:
        raise WeatherAPIError("City not found. Try adding a country code, such as Nagpur,IN.")
    if response.status_code == 429:
        raise WeatherAPIError("OpenWeatherMap rate limit reached. Try again later.")
    if response.status_code != 200:
        raise WeatherAPIError(f"OpenWeatherMap returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError:
        raise WeatherAPIError("OpenWeatherMap returned invalid JSON.") from None
    if not isinstance(payload, (dict, list)):
        raise WeatherAPIError("OpenWeatherMap returned an unexpected response.")
    return payload


def geocode(city: str, country: str = "IN") -> dict:
    """Return the first direct geocoding match in the given country."""
    if not city.strip():
        raise ValueError("Enter a city name.")
    matches = _get(
        "https://api.openweathermap.org/geo/1.0/direct",
        {"q": f"{city.strip()},{country}", "limit": 1},
    )
    if not matches:
        raise WeatherAPIError(f"No coordinates found for {city}, {country}.")
    return matches[0]


def fetch_air_quality(lat: float, lon: float) -> dict:
    return _get(
        "https://api.openweathermap.org/data/2.5/air_pollution",
        {"lat": lat, "lon": lon},
    )


def fetch_air_quality_history(lat: float, lon: float, start: int, end: int) -> dict:
    """Fetch historical air quality between Unix timestamps in seconds."""
    if start >= end:
        raise ValueError("The history end must be after its start.")
    return _get(
        "https://api.openweathermap.org/data/2.5/air_pollution/history",
        {"lat": lat, "lon": lon, "start": start, "end": end},
    )
