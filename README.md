# Annual Global Music Market Review (PPDS Team 7)

## Run locally
Requires Python 3.11 or newer (Render uses 3.13, set in `.python-version`).

```bash
pip install -r requirements.txt
python final/app.py
```

Open http://127.0.0.1:8050 in a browser. The database (`data/spotify_dashboard.db`) is included.

## Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --chdir final app:server`
