# Vibe Butler - Agent Guidelines & Rules

This project-scoped rule file lists constraints, solutions, and design choices discovered during development.

---

## 1. Windows Console Unicode Safety (CP1252)
- **Problem:** Emojis and other non-ASCII characters printed to stdout raise a `UnicodeEncodeError` when run on Windows shells utilizing default CP1252 encoding.
- **Rule:** Do not use emoji characters (e.g. 👉, 🛡️, 🔄) in stdout logs, print statements, or CLI demonstration helper scripts. Use standard ASCII markers instead.

## 2. Python 3.13 Asyncio Loop Lifecycle
- **Problem:** Running sequential synchronous `Runner.run(...)` queries in a single Python script triggers `RuntimeError: cannot schedule new futures after shutdown` under Python 3.13+. The internal generator closes the private event loop and default executor on the first completion, causing subsequent client requests to fail.
- **Rule:** When writing local python scripts executing multiple sequential queries, always use `Runner.run_async(...)` driven inside a single async event loop (`asyncio.run(main())`).

## 3. Local Server Startup Timeout Workaround
- **Problem:** On Windows, starting the local server via a plain `agents-cli run` command occasionally times out after 30 seconds due to slow cloud credential and telemetry client initialization.
- **Rule:** If the local server startup times out, start the uvicorn server manually in a separate background thread/terminal:
  ```bash
  uv run uvicorn app.fast_api_app:app --port 8000
  ```
  Then target it using:
  ```bash
  uv run agents-cli run --url http://127.0.0.1:8000 --mode adk --app-name app "YOUR MESSAGE"
  ```
