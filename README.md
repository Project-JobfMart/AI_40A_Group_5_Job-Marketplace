# JobMart Nepal — User Stories 1–18

This working tree follows the `JobMart-Updated` structure from the linked project and is intentionally limited to user stories 1–18. Stories 19–30 are not included; they can be added later without changing the existing commit history.

## Architecture

- `run.py` starts the Flask application created by `app/__init__.py`.
- `app/routes/`, `app/controllers/`, and `app/models/` separate HTTP, business, and database logic.
- `schema.sql` and `app/database/schema.sql` contain the MySQL schema for stories 1–18.
- `app/templates/` and `app/static/` provide the interface and client-side behavior.
- `tests/` contains automated tests; `features/` contains BDD scenarios for stories 1–18.

## Setup

1. Create and activate a virtual environment, then install dependencies:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set your database and mail environment variables.
3. Create the configured MySQL database, then initialize the schema:

   ```powershell
   flask --app run init-db
   python run.py
   ```

## Validation

```powershell
pytest tests/unit tests/integration
behave
```

See [CODE_MAP_AND_STORY_GUIDE.md](./CODE_MAP_AND_STORY_GUIDE.md) for the story-to-file map.
