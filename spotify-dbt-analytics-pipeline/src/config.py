"""Central config: loads .env and exposes settings as module-level constants."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


# Credentials are optional at import time: the sample-data path, dbt, and Streamlit never
# call Spotify. spotify_client.py calls require_credentials() before it authenticates.
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
SPOTIFY_REDIRECT_URI = os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8080/callback")

SPOTIFY_SCOPES = [
    "playlist-read-private",
    "playlist-read-collaborative",
    "user-library-read",
    "user-read-recently-played",
    "user-read-private",
]

DUCKDB_PATH = PROJECT_ROOT / os.environ.get("DUCKDB_PATH", "data/spotify.duckdb")
TOKEN_CACHE_PATH = PROJECT_ROOT / os.environ.get("TOKEN_CACHE_PATH", ".spotify_token_cache.json")


def require_credentials() -> None:
    """Raises a clear error if the Spotify app credentials aren't configured."""
    missing = [
        name
        for name, value in (
            ("SPOTIFY_CLIENT_ID", SPOTIFY_CLIENT_ID),
            ("SPOTIFY_CLIENT_SECRET", SPOTIFY_CLIENT_SECRET),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Missing required environment variable(s): {', '.join(missing)}. Set them in .env, "
            "or run `python -m scripts.seed_sample_data` to use sample data instead."
        )
