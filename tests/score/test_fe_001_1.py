"""SCORE-FE-001.1: win saves time; startup shows best time; worse time is kept."""

import io
from pathlib import Path
from unittest.mock import MagicMock


def test_score_fe_001_1_s1_given_win_when_loop_runs_then_elapsed_saved_announced(
    monkeypatch,
):
    # GIVEN a GameLoop wired with a mock ScoreAdapter, scores={}, difficulty='beginner'
    from minesweeper.cli.loop import GameLoop, GameSession
    from minesweeper.score.adapter import ScoreAdapter

    mock_adapter = MagicMock(spec=ScoreAdapter)
    mock_adapter.update_best_time.return_value = {"beginner": 0.1}
    mock_adapter.save.return_value = None

    score_path = Path("/tmp/test_scores_fe_001_1.json")
    scores: dict = {}

    session = GameSession(rows=2, cols=2, mines=1, seed=42)
    state = session.state
    rows, cols = state.dimensions
    safe_cells = [
        (r, c) for r in range(rows) for c in range(cols) if state.board.at(r, c) != "*"
    ]
    reveal_cmds = "\n".join(f"r {r} {c}" for r, c in safe_cells)
    stream_in = io.StringIO(reveal_cmds + "\nq\n")
    stream_out = io.StringIO()

    # WHEN GameLoop.run is called with scores and difficulty
    exit_code = GameLoop.run(
        session,
        stream_in,
        stream_out,
        score_adapter=mock_adapter,
        score_path=score_path,
        scores=scores,
        difficulty="beginner",
    )

    # THEN exit code is 0 and win is announced
    assert exit_code == 0
    output = stream_out.getvalue()
    assert "won" in output.lower()

    # AND update_best_time was called once with correct positional args
    mock_adapter.update_best_time.assert_called_once()
    call_args = mock_adapter.update_best_time.call_args
    assert call_args[0][0] == {}  # scores
    assert call_args[0][1] == "beginner"  # difficulty
    elapsed = call_args[0][2]
    assert isinstance(elapsed, float)
    assert elapsed >= 0.0

    # AND save was called with the updated scores dict
    mock_adapter.save.assert_called_once_with(score_path, {"beginner": 0.1})


def test_score_fe_001_1_s2_given_prior_best_when_worse_time_then_save_keeps_record(
    monkeypatch,
):
    # GIVEN a GameLoop wired with scores={'beginner': 30.0}; new elapsed time is worse
    from minesweeper.cli.loop import GameLoop, GameSession
    from minesweeper.score.adapter import ScoreAdapter

    mock_adapter = MagicMock(spec=ScoreAdapter)
    # update_best_time returns old best because new time is worse
    mock_adapter.update_best_time.return_value = {"beginner": 30.0}
    mock_adapter.save.return_value = None
    mock_adapter.format_best_times.return_value = "Best times:\n  beginner: 30.0s"

    score_path = Path("/tmp/test_scores2.json")
    scores = {"beginner": 30.0}

    session = GameSession(rows=2, cols=2, mines=1, seed=42)
    state = session.state
    rows, cols = state.dimensions
    safe_cells = [
        (r, c) for r in range(rows) for c in range(cols) if state.board.at(r, c) != "*"
    ]
    reveal_cmds = "\n".join(f"r {r} {c}" for r, c in safe_cells)
    stream_in = io.StringIO(reveal_cmds + "\nq\n")
    stream_out = io.StringIO()

    # WHEN GameLoop.run is called; it wins and calls update_best_time + save
    GameLoop.run(
        session,
        stream_in,
        stream_out,
        score_adapter=mock_adapter,
        score_path=score_path,
        scores=scores,
        difficulty="beginner",
    )

    # THEN save was called with the dict from update_best_time (old best preserved)
    mock_adapter.save.assert_called_once_with(score_path, {"beginner": 30.0})


def test_score_fe_001_1_s3_given_existing_best_when_startup_then_output_includes_time():
    """SCORE-FE-001.1-S3: startup output includes the best time for the difficulty."""
    # GIVEN a GameLoop with scores={'beginner': 42.5}, difficulty='beginner'
    from minesweeper.cli.loop import GameLoop, GameSession
    from minesweeper.score.adapter import ScoreAdapter

    mock_adapter = MagicMock(spec=ScoreAdapter)
    mock_adapter.format_best_times.return_value = "Best times:\n  beginner: 42.5s"
    mock_adapter.update_best_time.return_value = {"beginner": 42.5}

    scores = {"beginner": 42.5}

    session = GameSession(rows=2, cols=2, mines=1, seed=42)
    stream_in = io.StringIO("q\n")  # quit immediately — no win
    stream_out = io.StringIO()

    # WHEN GameLoop.run starts up
    GameLoop.run(
        session,
        stream_in,
        stream_out,
        score_adapter=mock_adapter,
        scores=scores,
        difficulty="beginner",
    )

    # THEN format_best_times was called with the scores dict
    mock_adapter.format_best_times.assert_called_once_with(scores)

    # AND the output before the first prompt includes the best time text
    output = stream_out.getvalue()
    assert "Best times" in output
    assert "42.5s" in output
