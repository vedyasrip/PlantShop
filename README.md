# Verdant Market

A small plant shop demo with a static frontend, Python backend API, and temporary SQLite database.

Run it from this folder:

```bash
python3 server.py
```

Then open http://localhost:8000.

The server recreates `plants_temp.sqlite` on startup and seeds sample plants. The frontend fetches `/api/plants` and posts checkout data to `/api/checkout`.
