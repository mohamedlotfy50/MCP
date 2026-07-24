# Folder 3 — MCP (remote tool server)

This folder is the point of the whole demo. The tools no longer live in the LLM
app. They run on a **standalone MCP server** over **streamable HTTP**. The LLM
client discovers them at runtime over the protocol and calls them remotely.

## Files

- `server.py` — MCP server. Exposes the two weather tools over streamable HTTP.
- `client.py` — Gemini (OpenAI-compatible) client that connects to the server,
  discovers its tools, and runs the LLM tool loop through MCP.

## Run

Use **two terminals**.

Terminal 1 — start the remote MCP server:
```bash
python 3_mcp/server.py
```
You should see it listening on `http://127.0.0.1:8000/mcp`.

Terminal 2 — run the LLM client that connects to it:
```bash
python 3_mcp/client.py
```

You'll see the client discover the tools over MCP, then the model call them
remotely to answer "What is the weather at my current location?".

## Why this beats folder 2

| Folder 2 (non-standard)                | Folder 3 (MCP)                          |
|----------------------------------------|-----------------------------------------|
| tool schemas hand-written in client    | schemas discovered at runtime          |
| dispatch via manual `if/elif` ladder    | dispatch via standard protocol         |
| tools bundled in client process         | tools on a separate remote server      |
| adding a tool = new client build        | adding a tool = server change only      |

## Notes

- Make sure `MCP_SERVER_URL` in `.env` matches the host/port the server prints.
  To expose the server to another machine, set `MCP_HOST=0.0.0.0` and point the
  client at that machine's URL.
