"""
Folder 2 — the weather tool functions (NON-standard, in-process).

These are plain Python functions bundled INSIDE the client. The client
hand-writes their JSON schemas and dispatches calls with a manual if/elif
ladder in main.py. This works, but it is tightly coupled and non-standard —
the opposite of what MCP (folder 3) provides.

Two tools:
  1. get_weather_by_city_name(city_name)
  2. get_weather_at_user_location()   <- merged: IP geolocation + weather fetch
"""

import os
from pathlib import Path
from typing import Any, Dict

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

WEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")
WEATHER_BASE_URL = os.environ.get("OPENWEATHER_BASE_URL", "https://api.openweathermap.org")


def get_weather_by_city_name(city_name: str) -> Dict[str, Any]:
    """Retrieves current weather data from the OpenWeatherMap API for a specified city."""
    response = requests.get(
        f"{WEATHER_BASE_URL}/data/2.5/weather",
        params={"q": city_name, "appid": WEATHER_API_KEY},
    )
    return response.json()


def get_weather_at_user_location() -> Dict[str, Any]:
    """Resolves the caller's public IP to lat/long and returns the current weather there.

    This merges two steps into one server-side round trip:
      1. IP-based geolocation (http://ip-api.com/json) -> lat, lon
      2. OpenWeatherMap current weather for those coordinates
    """
    geo = requests.get("http://ip-api.com/json").json()
    lat = geo.get("lat")
    lon = geo.get("lon")
    if lat is None or lon is None:
        return {"error": "could not determine location from IP", "geo": geo}

    weather = requests.get(
        f"{WEATHER_BASE_URL}/data/2.5/weather",
        params={"lat": lat, "lon": lon, "appid": WEATHER_API_KEY},
    ).json()

    # attach the resolved location context for the model
    weather["_location"] = {"city": geo.get("city"), "country": geo.get("country"),
                            "lat": lat, "lon": lon}
    return weather
