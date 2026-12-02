"""Tests for SCORE-BE-002.1: ScoreAdapter — load with graceful degradation."""

from minesweeper.score.adapter import ScoreAdapter


def test_score_adapter_importable():
    """SCORE-INFRA-002.1-S1: ScoreAdapter can be imported without error."""
    pass  # import at module level above already proves this


def test_score_be_002_1_s1_given_missing_file_when_load_then_empty_dict(
    tmp_path,
):
    # GIVEN a path that does not exist on disk
    path = tmp_path / "scores.json"

    # WHEN ScoreAdapter.load is called
    result = ScoreAdapter.load(path)

    # THEN the return value is {} and no exception is raised
    assert result == {}
