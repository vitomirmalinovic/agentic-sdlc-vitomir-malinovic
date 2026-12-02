"""SCORE-STORY-002: degrade gracefully on a missing or malformed score file."""

import io
import logging

from minesweeper.cli.loop import GameLoop, GameSession
from minesweeper.score.adapter import ScoreAdapter
from tests.score.helpers import run_game, winning_moves


def test_score_story_002_s1_given_no_file_when_load_then_empty_and_nothing_written(
    tmp_path,
):
    # GIVEN no file exists at the score path
    path = tmp_path / "scores.json"

    # WHEN ScoreAdapter.load(path) is called
    result = ScoreAdapter.load(path)

    # THEN it returns {} without raising and writes nothing to disk
    assert result == {}
    assert list(tmp_path.iterdir()) == []


def test_score_story_002_s2_given_invalid_json_when_load_then_empty_and_warns(
    tmp_path, caplog
):
    # GIVEN the score file contains text that is not valid JSON
    path = tmp_path / "scores.json"
    path.write_text("not valid JSON {{{", encoding="utf-8")

    # WHEN ScoreAdapter.load(path) is called
    with caplog.at_level(logging.WARNING):
        result = ScoreAdapter.load(path)

    # THEN it returns {} and logs a WARNING that names the file
    assert result == {}
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings
    assert str(path) in warnings[0].getMessage()


def test_score_story_002_s3_given_non_dict_json_when_load_then_empty_and_warns(
    tmp_path, caplog
):
    # GIVEN the score file contains valid JSON that is not an object
    path = tmp_path / "scores.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")

    # WHEN ScoreAdapter.load(path) is called
    with caplog.at_level(logging.WARNING):
        result = ScoreAdapter.load(path)

    # THEN it returns {} and logs a WARNING that names the file
    assert result == {}
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings
    assert str(path) in warnings[0].getMessage()


def test_score_story_002_s4_given_valid_dict_when_load_then_returned(tmp_path):
    # GIVEN the score file contains a valid JSON object
    path = tmp_path / "scores.json"
    path.write_text('{"beginner": 42.5}', encoding="utf-8")

    # WHEN ScoreAdapter.load(path) is called
    result = ScoreAdapter.load(path)

    # THEN the records are returned unchanged
    assert result == {"beginner": 42.5}


def test_score_story_002_s5_given_unwritable_path_when_save_then_swallowed_and_warns(
    tmp_path, caplog
):
    # GIVEN a save target whose parent is a regular file, so the write fails
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("x", encoding="utf-8")
    path = blocker / "scores.json"

    # WHEN ScoreAdapter.save is called and the write raises OSError
    with caplog.at_level(logging.WARNING):
        ScoreAdapter.save(path, {"beginner": 42.5})

    # THEN no exception propagates and a WARNING mentions the failure
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings
    assert str(path) in warnings[0].getMessage()


def test_score_story_002_s6_given_missing_file_when_cli_starts_then_prompt_exit_0(
    tmp_path,
):
    # GIVEN no score file exists at the configured path
    path = tmp_path / "missing" / "scores.json"

    # WHEN the game is started via python -m minesweeper and the player quits
    result = run_game(path, "quit\n")

    # THEN the first board is shown and the process exits 0 without a traceback
    assert result.returncode == 0
    assert result.stdout.startswith("Minesweeper 9x9")
    assert "Traceback" not in result.stderr
    assert not path.exists()


def test_score_story_002_s7_given_win_when_save_raises_then_win_shown_and_loop_goes_on(
    monkeypatch,
):
    # GIVEN a seeded game the player is about to win, and save raises OSError
    def failing_save(path, data):
        raise OSError("Permission denied")

    monkeypatch.setattr(ScoreAdapter, "save", staticmethod(failing_save))
    session = GameSession(rows=3, cols=3, mines=1, seed=42)
    stream_in = io.StringIO(winning_moves(3, 3, 1, 42) + "r 2 2\nquit\n")
    stream_out = io.StringIO()

    # WHEN GameLoop calls ScoreAdapter.save to record the best time
    exit_code = GameLoop.run(
        session,
        stream_in,
        stream_out,
        score_adapter=ScoreAdapter,
        score_path="/unused/scores.json",
        scores={},
        difficulty="custom",
    )

    # THEN nothing propagates, the win is announced once, and the loop
    # keeps accepting commands until quit
    output = stream_out.getvalue()
    assert exit_code == 0
    assert output.count("You won!") == 1
    assert output.rstrip().splitlines()[-4].endswith("status: won")
