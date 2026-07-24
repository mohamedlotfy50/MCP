# Folder 1 — Normal LLM (no tools)

Run:
```bash
python main.py
```

The model is asked for the **current** weather in London but is given no tools.
Because an LLM only knows what was in its training data, it cannot access
real-time data on its own. You'll see it either:
- hedge ("I don't have access to live data"), or
- produce a confident but invented answer.

Either way it's not trustworthy — that's the gap folders 2 and 3 close.

Config is read from the shared `D:\mcp_demo\.env` (`GEMINI_API_KEY`,
`LLM_BASE_URL`, `LLM_MODEL`).
