# Luvidicus Movie Recommender

Luvidicus is a Python CLI that asks for a genre, mood, culture preference, and a favorite movie, then sends that prompt to a local Ollama model and stores the result in Postgres.

## Setup

1. Install dependencies:
   - `python -m pip install -r requirements.txt`
2. Make sure Ollama is running locally with the model configured in `script.py`:
   - endpoint: `http://localhost:11434/api/generate`
   - model: `llama3.2:latest`
3. Set Postgres connection variables before running:
   - `MOVIE_RECOMMENDER_DB_HOST`
   - `MOVIE_RECOMMENDER_DB_PORT`
   - `MOVIE_RECOMMENDER_DB_NAME`
   - `MOVIE_RECOMMENDER_DB_USER`
   - `MOVIE_RECOMMENDER_DB_PASSWORD`

## Run

- `python script.py`

## Current smoke tests

- Syntax check: `python -m py_compile script.py`
- Prompt smoke test:
  - `python -c "import script; print(script.build_prompt('Action', 'High-energy', 'Any', 'Mad Max: Fury Road', 3))"`

## Main flow

- `Get recommendations` builds a prompt, calls Ollama, prints the response, and saves it to the `recommendations` table.
- `View history` shows the 10 most recent saved recommendation runs.
- `Configure database` updates the in-memory Postgres connection settings for the current run and tests the connection.

