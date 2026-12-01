"""Tests for minesweeper/game/engine.py (GAME-BE-001.2 scenarios follow)."""

import importlib


def test_game_infra_001_2_s2_given_mirror_when_discovered_then_engine_importable():
    # GIVEN tests/game/test_engine.py mirrors minesweeper/game/engine.py (C6)
    # WHEN pytest discovers this file inside the container
    module = importlib.import_module("minesweeper.game.engine")

    # THEN the mirrored module is importable from the collected test
    assert module.__name__ == "minesweeper.game.engine"
