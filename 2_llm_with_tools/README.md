# Folder 2 — LLM with tools (non-standard)

Run:
```bash
python main.py
```

The model now answers real-time weather, but the integration is deliberately
**non-standard**:

- `tools.py` holds the two weather functions **inside the client process**.
- `main.py` **hand-writes** the OpenAI function-tool JSON schemas.
- Dispatch is a **manual `if/elif` ladder** (`run_tool`) that you must edit for
  every new tool.
- Adding a tool means editing the schema list, the dispatcher, and shipping a
  new client build.

That coupling is the problem MCP (folder 3) solves: tools move to a remote
server, schemas are discovered at runtime, dispatch goes through a standard
protocol, and the same server is reusable by other clients (incl. Claude).

Config is read from the shared `D:\mcp_demo\.env` (`GEMINI_API_KEY`,
`LLM_BASE_URL`, `LLM_MODEL`, `OPENWEATHER_API_KEY`).
