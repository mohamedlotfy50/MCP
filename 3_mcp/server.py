"""
Folder 3 — MCP SERVER (streamable HTTP / SSE).

This is the "remote server away from the LLM". It exposes the two weather
tools over the Model Context Protocol. Any MCP client — our client.py OR
Claude Desktop — can discover and call these tools at runtime. The tools live
in this separate process (potentially on another machine), not in the LLM app.

Run in its own terminal:
    python 3_mcp/server.py
Then connect with 3_mcp/client.py (or Claude Desktop, see README).

Transport: streamable HTTP (HTTP + SSE). This makes the server genuinely
remote-capable, unlike a stdio subprocess.
"""

import os
from pathlib import Path
from typing import Any, Dict

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

WEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")
WEATHER_BASE_URL = os.environ.get("OPENWEATHER_BASE_URL", "https://api.openweathermap.org")
MCP_HOST = os.environ.get("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.environ.get("MCP_PORT", "8000"))

mcp = FastMCP("weather")


@mcp.tool()
def get_weather_by_city_name(city_name: str) -> Dict[str, Any]:
    """Retrieves current weather data from the OpenWeatherMap API for a specified city."""
    response = requests.get(
        f"{WEATHER_BASE_URL}/data/2.5/weather",
        params={"q": city_name, "appid": WEATHER_API_KEY},
    )
    return response.json()


@mcp.tool()
def get_weather_at_user_location() -> Dict[str, Any]:
    """Resolves the caller's public IP to geographic coordinates and returns the current weather at that location.

    Merges two steps into one server-side round trip:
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

    weather["_location"] = {"city": geo.get("city"), "country": geo.get("country"),
                            "lat": lat, "lon": lon}
    return weather


if __name__ == "__main__":
    print(f"Weather MCP server starting on http://{MCP_HOST}:{MCP_PORT}/mcp")
    mcp.settings.host = MCP_HOST
    mcp.settings.port = MCP_PORT
    mcp.run(transport="streamable-http")
