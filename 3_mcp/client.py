"""
Folder 3 — MCP CLIENT.

The LLM (Gemini via the OpenAI-compatible endpoint) connects to the REMOTE MCP
server (server.py) over streamable HTTP. It does NOT know the tools at build
time — it discovers them at runtime via `list_tools()`, converts the MCP tool
schemas into OpenAI function-tool JSON, and runs the tool loop. When the model
asks to call a tool, the client invokes it THROUGH MCP (`session.call_tool`),
not by importing local Python functions.

Contrast with folder 2:
  - no hand-written schemas here (discovered over MCP)
  - no if/elif dispatch ladder (tools are called by name over the protocol)
  - the tools do NOT live in this process (they're on the remote server)

Prerequisite: start the server first
    python 3_mcp/server.py      (terminal 1)
then run this client
    python 3_mcp/client.py      (terminal 2)
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from typing import List, Dict, Any
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

API_KEY = os.environ.get("GEMINI_API_KEY", "")
BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")

QUESTION = "What is the weather at my current location?"


def mcp_tool_to_openai(tool) -> dict:
    """Convert an MCP tool (discovered at runtime) into an OpenAI function-tool schema."""
    properties = tool.inputSchema.get("properties", {})
    required = tool.inputSchema.get("required", [])
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


def tool_result_text(result) -> str:
    """Join all text content blocks returned by an MCP tool call."""
    texts = []
    for block in result.content:
        text = getattr(block, "text", None)
        if text is None:
            text = json.dumps(block.model_dump())
        texts.append(text)
    return "\n".join(texts)


async def run() -> None:
    if not API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Fill in D:\\mcp_demo\\.env first.")

    llm = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    print("=" * 70)
    print("FOLDER 3 — LLM via MCP (remote tool server)")
    print("=" * 70)
    print(f"Model        : {MODEL}")
    print(f"MCP server   : {MCP_SERVER_URL}")
    print(f"Question     : {QUESTION}\n")

    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            tools = tools_result.tools
            print(f"Discovered {len(tools)} tool(s) over MCP:")
            for t in tools:
                print(f"  - {t.name}: {t.description}")
            print()

            openai_tools = [mcp_tool_to_openai(t) for t in tools]

            messages: List[Dict[str, Any]] = [
                {"role": "user", "content": QUESTION}]

            for step in range(1, 6):
                response = llm.chat.completions.create(
                    model=MODEL, messages=messages,  # type: ignore
                    tools=openai_tools  # type: ignore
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
                    print(
                        f"[step {step}] model calls MCP tool: {name}({args})")
                    result = await session.call_tool(name, args)
                    content = tool_result_text(result)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "name": name,
                            "content": content,
                        }
                    )

    print("\nReached max tool-call steps without a final answer.")


if __name__ == "__main__":
    if sys.platform == "win32":
        # The default Windows Proactor loop leaks pipe transports that raise
        # "Event loop is closed" at GC time after the loop closes. A Selector
        # loop avoids this and works fine with the MCP http client. We create
        # it directly (instead of set_event_loop_policy, deprecated in 3.14).
        loop = asyncio.SelectorEventLoop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(run())
        finally:
            loop.close()
    else:
        asyncio.run(run())
