"""Tests for SCORE-FE-002.1-S2: OSError on win save does not crash the game."""

import io
from pathlib import Path
from unittest.mock import MagicMock

from minesweeper.cli.loop import GameLoop, GameSession
from minesweeper.score.adapter import ScoreAdapter


def test_score_fe_002_1_s2_given_win_when_save_raises_oserror_then_no_crash():
    # GIVEN a GameLoop wired with a ScoreAdapter whose save raises OSError
    mock_adapter = MagicMock(spec=ScoreAdapter)
    mock_adapter.save.side_effect = OSError("Permission denied")
    score_path = Path("/tmp/test_scores_fe_s2.json")

    session = GameSession(rows=2, cols=2, mines=1, seed=42)

    # Find safe cells from the initial state
    state = session.state
    rows, cols = state.dimensions
    safe_cells = [
        (r, c) for r in range(rows) for c in range(cols) if state.board.at(r, c) != "*"
    ]

    # Build input: reveal all safe cells to reach won, then quit
    reveal_cmds = "\n".join(f"r {r} {c}" for r, c in safe_cells)
    stream_in = io.StringIO(reveal_cmds + "\nq\n")
    stream_out = io.StringIO()

    # WHEN GameLoop.run is called with the score_adapter and score_path
    exit_code = GameLoop.run(
        session,
        stream_in,
        stream_out,
        score_adapter=mock_adapter,
        score_path=score_path,
    )

    # THEN no exception propagates, exit code is 0
    assert exit_code == 0

    # AND "won" appears in the output (case-insensitive)
    output = stream_out.getvalue()
    assert "won" in output.lower(), f"Expected 'won' in output, got: {output!r}"

    # AND save was called (and silently swallowed the OSError)
    mock_adapter.save.assert_called_once()
