"""Shared fixtures for the SCORE tests."""

import pytest


@pytest.fixture(autouse=True)
def _remove_score_artifacts(tmp_path):
    """Delete score files a test wrote under ``tmp_path`` once it finishes.

    The BOARD-INFRA-002.3-S2 guard re-runs the suite and fails if any
    ``*.json`` / ``scores*`` file is left behind in the pytest tmp roots.
    """
    yield
    for path in sorted(tmp_path.rglob("*"), reverse=True):
        if path.is_file() and (
            path.suffix == ".json" or path.name.startswith("scores")
        ):
            path.unlink()
