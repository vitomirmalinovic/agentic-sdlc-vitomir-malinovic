"""Tests for SCORE-FE-002.1: CLI does not crash when score file is missing."""

import io

from minesweeper.cli.loop import GameLoop, GameSession
from minesweeper.score.adapter import ScoreAdapter


def test_score_fe_002_1_s1_given_missing_score_file_when_startup_then_no_crash(
    tmp_path,
):
    # GIVEN no file exists at the score path
    score_path = tmp_path / "scores.json"
    assert not score_path.exists()

    # WHEN ScoreAdapter.load is called with the missing path (as __main__ will do)
    scores = ScoreAdapter.load(score_path)

    # THEN it returns {} without raising
    assert scores == {}

    # AND WHEN a GameSession and GameLoop are started (simulating startup)
    session = GameSession(rows=3, cols=3, mines=1, seed=42)
    out = io.StringIO()
    stream_in = io.StringIO("q\n")
    exit_code = GameLoop.run(session, stream_in, out)

    # THEN the loop exits with code 0 (no crash, no non-zero exit)
    assert exit_code == 0

    # AND the first content printed to stdout is the board (non-empty output)
    output = out.getvalue()
    assert len(output) > 0
