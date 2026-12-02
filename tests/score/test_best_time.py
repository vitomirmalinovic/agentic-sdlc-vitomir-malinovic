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
