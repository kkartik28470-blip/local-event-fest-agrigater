"""Adapters for explicitly authorized public event data sources."""

import requests
from flask import current_app


def fetch_json_source(url):
    """Fetch JSON only from a configured, authorized source; callers handle provider errors."""
    allowed = current_app.config.get("EVENT_API_URLS", [])
    if url not in allowed:
        raise ValueError("This event source is not configured.")
    response = requests.get(url, timeout=8, headers={"Accept": "application/json"})
    response.raise_for_status()
    return response.json()
