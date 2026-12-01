"""Tests for CLI-FE-003.1: reader — stdin lines fed to the parser (S1)."""

import io

from minesweeper.cli.parser import CommandParseError
from minesweeper.cli.reader import read_actions
from minesweeper.game import engine


def test_cli_fe_003_1_s1_given_fake_stdin_when_drained_then_parsed_in_order():
    # GIVEN a fake stdin with three lines followed by EOF
    stream = io.StringIO("r 0 0\nflag 1 1\njunk\n")

    # WHEN the loop drains the fake stdin, reading one line at a time
    results = list(read_actions(stream))

    # THEN the results in order are Reveal(0, 0), Flag(1, 1), CommandParseError
    assert isinstance(results[0], engine.Reveal)
    assert (results[0].row, results[0].col) == (0, 0)
    assert isinstance(results[1], engine.Flag)
    assert (results[1].row, results[1].col) == (1, 1)
    assert isinstance(results[2], CommandParseError)
    assert results[2].message == "unknown command: 'junk'"
    assert len(results) == 3


def test_cli_fe_003_1_s1_given_junk_line_when_parsed_then_loop_continues(capsys):
    # GIVEN a stream whose middle line is junk
    stream = io.StringIO("r 0 0\njunk\nflag 1 1\n")

    # WHEN the loop drains it, the junk line is reported, not fatal
    results = list(read_actions(stream))

    # THEN no exception propagated and the flag after junk was parsed
    assert isinstance(results[0], engine.Reveal)
    assert isinstance(results[1], CommandParseError)
    assert isinstance(results[2], engine.Flag)
    assert stream.readline() == ""  # EOF reached, not an error

    # THEN nothing was written to stdout by the reader or the parser
    captured = capsys.readouterr()
    assert captured.out == ""
