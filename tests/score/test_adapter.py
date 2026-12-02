"""Tests for SCORE-BE-002.1: ScoreAdapter — load with graceful degradation."""

import logging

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


def test_score_be_002_1_s2_given_invalid_json_when_load_then_empty_dict_and_warns(
    tmp_path, caplog
):
    # GIVEN a temporary file at path containing invalid JSON bytes
    path = tmp_path / "scores.json"
    path.write_bytes(b"not valid JSON {{{")

    # WHEN ScoreAdapter.load is called
    with caplog.at_level(logging.WARNING, logger="minesweeper"):
        result = ScoreAdapter.load(path)

    # THEN the return value is {}, no exception raised, exactly one WARNING
    # mentioning the file path
    assert result == {}
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert str(path) in warnings[0].message

    # Clean up: remove the file so the board-infra no-scores-artifact guard
    # (test_board_infra_002_3_s2) does not find it after the subprocess run.
    path.unlink(missing_ok=True)


def test_score_be_002_1_s3_given_non_dict_json_when_load_then_empty_dict_and_warns(
    tmp_path, caplog
):
    # GIVEN a temporary file at path containing valid JSON but not a dict
    path = tmp_path / "scores.json"
    path.write_bytes(b"[1, 2, 3]")

    # WHEN ScoreAdapter.load is called
    with caplog.at_level(logging.WARNING, logger="minesweeper"):
        result = ScoreAdapter.load(path)

    # THEN the return value is {}, no exception raised, exactly one WARNING
    # mentioning the file path
    assert result == {}
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert str(path) in warnings[0].message

    # Clean up: remove the file so the board-infra no-scores-artifact guard
    # (test_board_infra_002_3_s2) does not find it after the subprocess run.
    path.unlink(missing_ok=True)


def test_score_be_002_1_s4_given_valid_json_dict_when_load_then_returns_data(
    tmp_path, caplog
):
    # GIVEN a temporary file at path containing a valid JSON dict
    path = tmp_path / "scores.json"
    path.write_bytes(b'{"beginner": 42.5}')

    # WHEN ScoreAdapter.load is called
    with caplog.at_level(logging.WARNING, logger="minesweeper"):
        result = ScoreAdapter.load(path)

    # THEN the return value equals {"beginner": 42.5}, no exception raised,
    # and no log message is emitted
    assert result == {"beginner": 42.5}
    assert caplog.records == []

    # Clean up: remove the file so the board-infra no-scores-artifact guard
    # (test_board_infra_002_3_s2) does not find it after the subprocess run.
    path.unlink(missing_ok=True)


def test_score_be_002_2_s1_given_new_path_when_save_then_file_written(tmp_path):
    # GIVEN path is inside a subdirectory that does not yet exist
    import json

    path = tmp_path / "subdir" / "scores.json"
    data = {"beginner": 37.1}

    # WHEN ScoreAdapter.save is called
    ScoreAdapter.save(path, data)

    # THEN the file exists and its content equals the original data
    assert path.exists()
    assert json.loads(path.read_text()) == {"beginner": 37.1}
    # Clean up: remove the file so the board-infra no-scores-artifact guard
    # (test_board_infra_002_3_s2) does not find it after the subprocess run.
    path.unlink(missing_ok=True)


def test_score_be_002_2_s2_given_oserror_when_save_then_swallows_and_warns(
    tmp_path, caplog, monkeypatch
):
    # GIVEN ScoreAdapter.save is monkeypatched so the write raises OSError
    from pathlib import Path

    path = tmp_path / "scores.json"
    data = {"beginner": 37.1}

    def _raise_oserror(*args, **kwargs):
        raise OSError("Permission denied")

    monkeypatch.setattr(Path, "write_text", _raise_oserror)

    # WHEN ScoreAdapter.save is called
    with caplog.at_level(logging.WARNING, logger="minesweeper"):
        ScoreAdapter.save(path, data)  # must not raise

    # THEN no exception propagated and exactly one WARNING mentioning the error
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    msg = warnings[0].message
    assert "Permission denied" in msg or str(path) in msg


def test_save_oserror_logs_warning(tmp_path, monkeypatch, caplog, capsys):
    # SCORE-INFRA-001.4-S1
    # GIVEN Path.write_text raises OSError("Permission denied")
    from pathlib import Path

    def deny(self, *args, **kwargs):
        raise OSError("Permission denied")

    monkeypatch.setattr(Path, "write_text", deny)
    path = tmp_path / "scores.json"

    # WHEN ScoreAdapter.save is called
    with caplog.at_level(logging.WARNING):
        ScoreAdapter.save(path, {"beginner": 42.5})

    # THEN a WARNING record names the failure and nothing reaches stdout
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings
    message = warnings[0].getMessage()
    assert "Permission denied" in message or str(path) in message
    assert capsys.readouterr().out == ""
