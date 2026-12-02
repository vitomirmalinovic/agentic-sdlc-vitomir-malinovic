"""Tests for SCORE-BE-001.1: ScoreAdapter.update_best_time."""


def test_score_be_001_1_s1_given_empty_scores_when_update_then_new_entry_added():
    # GIVEN no prior record for any difficulty
    from minesweeper.score.adapter import ScoreAdapter

    scores = {}

    # WHEN update_best_time is called with a new difficulty and elapsed time
    result = ScoreAdapter.update_best_time(scores, "beginner", 42.5)

    # THEN the result contains the new entry and the original dict is unchanged
    assert result == {"beginner": 42.5}
    assert scores == {}


def test_score_be_001_1_s2_given_existing_record_when_better_time_then_record_lowered():
    """SCORE-BE-001.1-S2: update_best_time lowers the record when new time is better."""
    from minesweeper.score.adapter import ScoreAdapter

    # GIVEN an existing record of 60.0 for 'beginner'
    scores = {"beginner": 60.0}

    # WHEN update_best_time is called with a better elapsed time of 42.5
    result = ScoreAdapter.update_best_time(scores, "beginner", 42.5)

    # THEN the result has the lower time and the original dict is unchanged
    assert result == {"beginner": 42.5}
    assert scores == {"beginner": 60.0}


def test_score_be_001_1_s3_given_existing_record_when_worse_time_then_unchanged():
    """SCORE-BE-001.1-S3: update_best_time keeps record when new time is worse."""
    from minesweeper.score.adapter import ScoreAdapter

    # GIVEN an existing record of 42.5 for 'beginner'
    scores = {"beginner": 42.5}

    # WHEN update_best_time is called with a worse elapsed time of 75.0
    result = ScoreAdapter.update_best_time(scores, "beginner", 75.0)

    # THEN the result keeps the original best time and the original dict is unchanged
    assert result == {"beginner": 42.5}
    assert scores == {"beginner": 42.5}
