# Weather LLM Demo

A three-part demo that shows how an LLM goes from **not being able to answer**
real-time questions, to answering them with **hand-written (non-standard) tools**,
to answering them through the **Model Context Protocol (MCP)** — where the tools
live on a **remote server** that the LLM connects to and discovers at runtime.

```
1_normal_llm/        LLM with NO tools  -> fails / hallucinates on "weather right now"
2_llm_with_tools/    LLM + tools, but the integration is NOT standard
                     (hand-written JSON schemas + manual if/elif dispatch,
                      tools bundled inside the client process)
3_mcp/               Tools move to a remote MCP server (streamable HTTP).
                     The LLM client discovers them at runtime over MCP.
```

## The two weather tools (shared across folders 2 & 3)

Instead of three separate functions, we use two:

1. `get_weather_by_city_name(city_name)` — current weather for a named city.
2. `get_weather_at_user_location()` — resolves the caller's public IP to
   lat/long (via `ip-api.com`) **and** fetches the weather for those coordinates.
   (This merges the old `get_for_user_location_info` + `get_weather_by_lat_and_long`
   into one round-trip on the server side.)

## What is MCP and why folder 3?

The **Model Context Protocol (MCP)** is an open standard for connecting LLMs to
external data and tools. The core idea: instead of every app re-implementing and
hard-coding tool integrations, you put the tools on an **MCP server**. Any
**MCP client** (an LLM app, an IDE, …) can discover and call those tools at
runtime over a standard transport.

Key concepts:
- **Host / Client**: the LLM application that wants to use tools (folder 3's
  `client.py`).
- **Server**: the process that *exposes* the tools. Here it's `3_mcp/server.py`,
  running as a standalone process over **streamable HTTP** (HTTP + SSE).
- **Transport**: how client and server talk. We use **streamable HTTP** so the
  server is genuinely "remote" — it can run on another machine.
- **Discovery**: the client asks `list_tools()` and learns the tools and their
  JSON schemas at runtime — no hard-coded schemas in the client.

Compare the three folders:
- Folder 1: the model has no way to reach real-time data → can't answer.
- Folder 2: the client *does* give the model tools, but the integration is ad-hoc
  and **non-standard**: schemas are hand-written, dispatch is a manual
  `if/elif` ladder, and the tools are bundled **inside** the client.
- Folder 3: the tools live on a separate MCP server. The client doesn't know
  the tools at build time — it discovers them over the protocol. That
  decoupling and runtime discovery is the point of MCP.

## Setup

```bash
pip install -r requirements.txt
copy .env.example .env      # then fill in the keys
```

### Keys you need
- `OPENWEATHER_API_KEY` — free at https://openweathermap.org/api
- `GEMINI_API_KEY` — Google AI Studio

`.env` lives at the project root (`D:\mcp_demo\.env`) and is shared by all three
folders. It is git-ignored; only `.env.example` is committed.

> Note on model name: the reference notebooks used `gemini-3.x` IDs which are not
> valid Gemini model names. This demo defaults to `gemini-2.5-flash`. Change
> `LLM_MODEL` in `.env` to use any OpenAI-compatible model.

## Run order

```bash
# Folder 1 — plain LLM, no tools (expect it to fail / hedge on real-time weather)
python 1_normal_llm/main.py

# Folder 2 — LLM with hand-written tools (works, but non-standard)
python 2_llm_with_tools/main.py

# Folder 3 — MCP (run server and client in TWO terminals)
python 3_mcp/server.py          # terminal 1: starts the remote MCP server
python 3_mcp/client.py          # terminal 2: LLM connects to it over MCP
```
