"""SCORE-INFRA-002.1-S1: score package can be imported."""


def test_score_adapter_importable():
    """SCORE-INFRA-002.1-S1: ScoreAdapter can be imported without error."""
    from minesweeper.score.adapter import ScoreAdapter  # noqa: F401
