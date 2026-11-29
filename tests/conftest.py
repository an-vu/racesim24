""" Shared test setup """

import pytest
import routes


@pytest.fixture(autouse=True)
def leaderboard_file(tmp_path):
    """Every test keeps its leaderboard in a throwaway file, never the real record in data/."""
    routes.app.config["LEADERBOARD_PATH"] = str(tmp_path / "leaderboard.json")
    yield routes.app.config["LEADERBOARD_PATH"]
    routes.app.config.pop("LEADERBOARD_PATH", None)


@pytest.fixture(autouse=True)
def own_portraits(tmp_path):
    """Every test looks for pictures of its own in a throwaway folder, never the real data/portraits."""
    folder = tmp_path / "portraits"
    folder.mkdir()
    routes.app.config["OWN_PORTRAITS"] = str(folder)
    yield folder
    routes.app.config.pop("OWN_PORTRAITS", None)
