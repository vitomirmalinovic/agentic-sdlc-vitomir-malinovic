"""Tests for minesweeper/game/state.py (GAME-BE-001.1 scenarios follow)."""

import importlib


def test_game_infra_001_2_s2_given_mirror_when_discovered_then_state_importable():
    # GIVEN tests/game/test_state.py mirrors minesweeper/game/state.py (C6)
    # WHEN pytest discovers this file inside the container
    module = importlib.import_module("minesweeper.game.state")

    # THEN the mirrored module is importable from the collected test
    assert module.__name__ == "minesweeper.game.state"
