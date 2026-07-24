"""
Folder 1 — Normal LLM (NO tools).

The model is asked a real-time question ("weather right now") but is given no
way to reach live data. Expect it to either hedge ("I can't access real-time
data") or hallucinate a plausible-sounding but invented answer.

This is the baseline that motivates the rest of the demo:
  - Folder 2 fixes it with tools, but in a non-standard, hand-rolled way.
  - Folder 3 fixes it properly with MCP (a remote, discoverable tool server).
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

API_KEY = os.environ.get("GEMINI_API_KEY", "")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")

QUESTION = "What is the weather in London right now? Give me the current temperature."


def main() -> None:
    if not API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Fill in D:\\mcp_demo\\.env first.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    print("=" * 70)
    print("FOLDER 1 — Plain LLM, NO tools")
    print("=" * 70)
    print(f"Model : {MODEL}")
    print(f"Question: {QUESTION}\n")
    print("Note: the model has NO tools, so it cannot access live weather data.\n")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
    )

    answer = response.choices[0].message.content
    print("LLM response:\n")
    print(answer)

    print("\n" + "-" * 70)
    print("Notice the model cannot give a trustworthy *current* reading.")
    print("That gap is exactly what folders 2 and 3 close.")


if __name__ == "__main__":
    main()
