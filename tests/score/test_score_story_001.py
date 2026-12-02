"""SCORE-STORY-001: persist best clear times per difficulty to local JSON."""

import json

from minesweeper.score.adapter import ScoreAdapter
from tests.score.helpers import run_game, winning_moves


def test_score_story_001_s1_given_no_record_when_win_saved_then_file_has_time(
    tmp_path,
):
    # GIVEN no prior records and a beginner win in 42.5 seconds
    path = tmp_path / "scores.json"

    # WHEN the best time is updated and saved
    updated = ScoreAdapter.update_best_time({}, "beginner", 42.5)
    ScoreAdapter.save(path, updated)

    # THEN the returned dict and the file both hold the new record
    assert updated == {"beginner": 42.5}
    assert json.loads(path.read_text(encoding="utf-8")) == {"beginner": 42.5}


def test_score_story_001_s2_given_worse_record_when_better_time_then_updated():
    # GIVEN an existing beginner record of 60 seconds
    scores = {"beginner": 60.0}

    # WHEN a 42.5 second win is recorded
    updated = ScoreAdapter.update_best_time(scores, "beginner", 42.5)

    # THEN the record improves and the input dict is not mutated
    assert updated == {"beginner": 42.5}
    assert scores == {"beginner": 60.0}


def test_score_story_001_s3_given_better_record_when_worse_time_then_kept():
    # GIVEN an existing beginner record of 42.5 seconds
    scores = {"beginner": 42.5}

    # WHEN a slower 75 second win is recorded
    updated = ScoreAdapter.update_best_time(scores, "beginner", 75.0)

    # THEN the record is unchanged and the input dict is not mutated
    assert updated == {"beginner": 42.5}
    assert scores == {"beginner": 42.5}


def test_score_story_001_s4_given_records_when_beginner_starts_then_listed_sorted(
    tmp_path,
):
    # GIVEN the score file holds beginner and expert records
    path = tmp_path / "scores.json"
    path.write_text('{"expert": 120.3, "beginner": 42.5}', encoding="utf-8")

    # WHEN a beginner game (default 9x9, 10 mines) is started and quit
    result = run_game(path, "quit\n")

    # THEN the startup output lists the records alphabetically
    assert result.returncode == 0
    assert "beginner: 42.5s" in result.stdout
    assert result.stdout.index("beginner:") < result.stdout.index("expert:")


def test_score_story_001_s4b_given_cli_win_when_quit_then_record_persisted(tmp_path):
    # GIVEN an empty score file location and a seeded 3x3 custom game
    path = tmp_path / "scores.json"
    moves = winning_moves(3, 3, 1, 42)

    # WHEN the player wins through the real entry point
    result = run_game(
        path,
        moves + "quit\n",
        "--rows",
        "3",
        "--cols",
        "3",
        "--mines",
        "1",
        "--seed",
        "42",
    )

    # THEN the win is announced and the best time is written for that preset
    assert result.returncode == 0
    assert "You won!" in result.stdout
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert list(saved) == ["custom-3x3-1"]
    assert saved["custom-3x3-1"] >= 0.0
