"""Tests for SCORE-BE-001.1: ScoreAdapter.update_best_time.

Also covers SCORE-BE-001.2: format_best_times.
"""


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


def test_score_be_001_2_s1_given_empty_scores_when_format_then_no_records_msg():
    """SCORE-BE-001.2-S1: format_best_times returns 'No records yet.' for empty dict."""
    from minesweeper.score.adapter import ScoreAdapter

    # GIVEN an empty scores dict
    scores = {}

    # WHEN format_best_times is called
    result = ScoreAdapter.format_best_times(scores)

    # THEN the result is the 'No records yet.' string
    assert result == "No records yet."


def test_score_be_001_2_s2_given_non_empty_scores_when_format_then_sorted_alpha():
    """SCORE-BE-001.2-S2: format_best_times returns sorted alphabetical listing."""
    from minesweeper.score.adapter import ScoreAdapter

    # GIVEN a non-empty scores dict with difficulties in reverse alphabetical order
    scores = {"expert": 120.3, "beginner": 42.5}

    # WHEN format_best_times is called
    result = ScoreAdapter.format_best_times(scores)

    # THEN the result lists difficulties alphabetically with their times
    expected = "Best times:\n  beginner: 42.5s\n  expert: 120.3s"
    assert result == expected
