""" Shared test setup """

import pytest
import routes


@pytest.fixture(autouse=True)
def leaderboard_file(tmp_path):
    """Every test keeps its leaderboard in a throwaway file, never the real record in data/."""
    routes.app.config["LEADERBOARD_PATH"] = str(tmp_path / "leaderboard.json")
    yield routes.app.config["LEADERBOARD_PATH"]
    routes.app.config.pop("LEADERBOARD_PATH", None)
