# Copilot Instructions

## Commands

- Run the app with `python script.py`.
- The script expects a local Ollama server at `http://localhost:11434` and the `llama3.2:latest` model configured in `script.py`.
- There are no checked-in build, test, lint, or single-test commands in this repository yet.

## High-level architecture

- This repository is a single-file Python CLI app. `README.md` only identifies the project at a high level; the implementation lives entirely in `script.py`.
- `script.py` is organized around a simple request flow:
  1. `main()` renders the terminal UI and gathers user input.
  2. `pick_from_menu()` handles numbered menu selection and returns the selected label.
  3. `build_prompt()` turns the chosen genre, mood, favorite movie, and requested count into the exact prompt sent to the model.
  4. `get_recommendations()` sends one non-streaming POST request to Ollama's `/api/generate` endpoint and returns the `response` field from the JSON payload.
  5. `main()` prints the recommendations, then restarts by calling itself again when the user enters `y`.
- There is no persistent storage, no background worker, and no separate API layer. All state is transient and lives in local variables during a single CLI run.
- The only external integration is Ollama over HTTP through the `requests` library. The script does not stream tokens, cache responses, or transform the model output beyond printing it.
- User choices flow through the script as plain strings:
  - genre and mood come from the fixed `GENRES` and `MOODS` lists,
  - favorite movie comes from free-text input,
  - recommendation count is validated and converted to an `int`,
  - those values are interpolated directly into the prompt template.
- The module-level constants at the top of `script.py` are effectively the app configuration layer. Changing models, endpoints, or the available menu options happens there instead of through environment variables or config files.

## Key conventions

- Keep changes lightweight unless the task clearly requires a refactor: the current app is intentionally script-sized and centered in `script.py`.
- Treat the prompt text in `build_prompt()` as part of the app's contract. Output formatting is controlled there, and the current CLI expects a numbered recommendation list with no extra wrapper text.
- Menu helpers return the selected string values, not menu indexes. Downstream logic should work with labels like `"Action"` or `"Relaxed"`.
- Ollama integration is local-first and synchronous: endpoint and model are module constants, requests use `"stream": False`, and the response parser expects a top-level `"response"` key.
- Validation and failures are surfaced directly. Numeric input is validated inline with retry loops, and HTTP errors are allowed to raise via `response.raise_for_status()` instead of being silently handled.
