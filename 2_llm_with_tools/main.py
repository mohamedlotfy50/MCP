"""
Folder 2 — LLM with tools, NON-standard integration.

The model CAN now answer real-time weather questions, but look at the cost:
  - Tool JSON schemas are HAND-WRITTEN below (DRY-violating, error-prone).
  - Tool dispatch is a manual if/elif ladder that must be edited for every new tool.
  - The tools live INSIDE this client process (tight coupling).

Folder 3 (MCP) removes all of that: schemas are discovered at runtime, dispatch
goes through a standard protocol, and the tools run on a separate remote server
that Claude can also use.
"""

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from tools import get_weather_at_user_location, get_weather_by_city_name
from typing import List, Dict, Any


ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

API_KEY = os.environ.get("GEMINI_API_KEY", "")
BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")

QUESTION = "What is the weather at my current location?"

# --- Hand-written, non-standard tool schemas ---------------------------------
# (In folder 3 these are DISCOVERED from the MCP server — no hand-writing.)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_by_city_name",
            "description": "Retrieves current weather data from the OpenWeatherMap API for a specified city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_name": {
                        "type": "string",
                        "description": "The target city name (e.g., 'London' or 'New York,US').",
                    }
                },
                "required": ["city_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather_at_user_location",
            "description": "Resolves the caller's public IP to geographic coordinates and returns the current weather at that location.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


def run_tool(name: str, args: dict) -> str:
    """Manual dispatch — must be edited whenever a tool is added/renamed. Non-standard."""
    if name == "get_weather_by_city_name":
        city_name = args.get("city_name")
        if not city_name:
            raise ValueError("city_name is required")
        return json.dumps(get_weather_by_city_name(city_name=city_name))
    if name == "get_weather_at_user_location":
        return json.dumps(get_weather_at_user_location())
    raise ValueError(f"Unknown tool: {name}")


def main() -> None:
    if not API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Fill in D:\\mcp_demo\\.env first.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    print("=" * 70)
    print("FOLDER 2 — LLM with tools (NON-standard integration)")
    print("=" * 70)
    print(f"Model: {MODEL}")
    print(f"Question: {QUESTION}\n")

    messages: List[Dict[str, Any]] = [{"role": "user", "content": QUESTION}]

    # Manual tool-calling loop (this is exactly the kind of glue MCP replaces).
    for step in range(1, 6):
        response = client.chat.completions.create(
            model=MODEL, messages=messages,  # type: ignore
            tools=TOOLS  # type: ignore
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            print("Final answer:\n")
            print(msg.content)
            return

        messages.append(
            {
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
            }
        )

        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments or "{}")
            print(f"[step {step}] model calls tool: {name}({args})")
            result = run_tool(name, args)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": name,
                    "content": result,
                }
            )

    print("\nReached max tool-call steps without a final answer.")


if __name__ == "__main__":
    main()
