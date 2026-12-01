"""Tests for CLI-INFRA-003.1: CommandParser — parser module present and usable."""

from minesweeper.cli.parser import CommandParseError, CommandParser
from minesweeper.game import engine


def _assert_reveal(action, row, col):
    assert isinstance(action, engine.Reveal)
    assert (action.row, action.col) == (row, col)


def _assert_flag(action, row, col):
    assert isinstance(action, engine.Flag)
    assert (action.row, action.col) == (row, col)


def test_cli_infra_003_1_s1_given_parser_when_reveal_and_flag_cmds_then_actions():
    # GIVEN minesweeper.cli.parser exposes CommandParser.parse (no state, no RNG)
    parser = CommandParser

    # WHEN reveal commands are parsed (full verb and alias)
    a = parser.parse("reveal 1 1")
    b = parser.parse("r 1 1")

    # THEN both return Reveal(1, 1) — zero-based row and column
    _assert_reveal(a, 1, 1)
    _assert_reveal(b, 1, 1)

    # WHEN flag commands are parsed
    c = parser.parse("flag 2 3")
    d = parser.parse("f 2 3")

    # THEN both return Flag(2, 3)
    _assert_flag(c, 2, 3)
    _assert_flag(d, 2, 3)


def test_cli_infra_003_1_s1_given_unknown_verb_when_parsed_then_command_parse_error():
    # GIVEN CommandParser.parse with no board, no GameState, no RNG

    # WHEN an unknown verb is parsed
    result = CommandParser.parse("move 1 1")

    # THEN a CommandParseError value is returned (never raised) with the message
    assert isinstance(result, CommandParseError)
    assert result.message == "unknown command: 'move'"


def test_cli_infra_003_1_s1_given_engine_module_when_imported_then_flag_exists():
    # GIVEN minesweeper.game.engine is imported by the parser

    # WHEN the module is inspected

    # THEN Flag is defined alongside Reveal (Action = Reveal | Flag, §12.2)
    assert hasattr(engine, "Flag")
    assert hasattr(engine, "Reveal")
    assert "Flag" in engine.__all__
