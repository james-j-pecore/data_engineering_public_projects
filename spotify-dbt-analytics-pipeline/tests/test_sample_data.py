"""The sample-data path must work without Spotify credentials; the live path must not."""

import duckdb
import pytest

from scripts import seed_sample_data
from src import config, spotify_client


@pytest.fixture(autouse=True)
def no_credentials(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SPOTIFY_CLIENT_ID", "")
    monkeypatch.setattr(config, "SPOTIFY_CLIENT_SECRET", "")
    monkeypatch.setattr(config, "DUCKDB_PATH", tmp_path / "spotify.duckdb")
    monkeypatch.setattr(config, "TOKEN_CACHE_PATH", tmp_path / "token.json")


def test_sample_data_loads_without_credentials():
    seed_sample_data.main()
    con = duckdb.connect(str(config.DUCKDB_PATH))
    assert con.execute("SELECT count(*) FROM raw.tracks").fetchone()[0] > 0
    con.close()


def test_live_api_without_credentials_gives_clear_error():
    with pytest.raises(RuntimeError, match="SPOTIFY_CLIENT_ID"):
        spotify_client.get_access_token()
