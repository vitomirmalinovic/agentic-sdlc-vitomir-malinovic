"""Tests for CLI-INFRA-004.1-S1: Docker — loop tests and playable image."""

import io
import json
import re
import sys
from pathlib import Path

from minesweeper.cli.loop import GameLoop, GameSession
from minesweeper.cli.parser import CommandParseError, CommandParser, Quit, Restart
from minesweeper.cli.setup import new_game
from minesweeper.game.engine import GameEngine, Reveal
from minesweeper.game.state import GameState

REPO_ROOT = Path(__file__).resolve().parents[2]
PLAY_DOCKERFILE = REPO_ROOT / "Dockerfile.play"


def _visibility_grid(state: GameState) -> list[list[str]]:
    """Return a state's per-cell visibility as a nested list of strings."""
    rows, cols = state.dimensions
    return [[state.visibility_at(r, c) for c in range(cols)] for r in range(rows)]


def _dockerfile_instruction(path: Path, name: str) -> list[str] | None:
    """Parse an exec- or shell-form instruction (e.g. CMD, ENTRYPOINT)."""
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if not stripped.upper().startswith(name.upper()):
            continue
        payload = stripped[len(name) :].strip()
        if payload.startswith("["):
            return json.loads(payload)
        return ["/bin/sh", "-c", payload]
    return None


def test_cli_infra_004_1_s1a_given_kata_tests_when_run_then_loop_test_discovered():
    # GIVEN this test runs inside the kata-tests image built FROM python:3.12-slim
    assert (sys.version_info.major, sys.version_info.minor) == (3, 12)

    # and the loop source and its mirrored test exist (convention C6)
    assert (REPO_ROOT / "minesweeper" / "cli" / "loop.py").is_file()
    assert (REPO_ROOT / "tests" / "cli" / "test_loop.py").is_file()

    # and requirements.txt lists exactly one pinned, test-only package: pytest
    requirement_lines = [
        line.strip()
        for line in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert len(requirement_lines) == 1
    assert re.fullmatch(r"pytest==[\d.]+", requirement_lines[0])

    # WHEN docker run --rm kata-tests runs python -m pytest tests/
    # THEN the kata-tests image keeps that default command (exec-form CMD)
    assert _dockerfile_instruction(REPO_ROOT / "Dockerfile", "CMD") == [
        "python",
        "-m",
        "pytest",
        "tests/",
    ]

    # and this test is the mirrored test for the loop module, under tests/cli/
    assert (
        Path(__file__).resolve()
        == (REPO_ROOT / "tests" / "cli" / "test_loop.py").resolve()
    )


def test_cli_infra_004_1_s1b_given_play_dockerfile_when_built_then_python312_sources():
    # GIVEN the playable image is defined by Dockerfile.play at the repo root
    assert PLAY_DOCKERFILE.is_file()

    text = PLAY_DOCKERFILE.read_text()
    from_lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip().upper().startswith("FROM")
    ]

    # WHEN docker build -t minesweeper -f Dockerfile.play . is run
    # THEN the image is based on python:3.12-slim
    assert from_lines, "Dockerfile.play has no FROM instruction"
    assert from_lines[0].upper().startswith("FROM PYTHON:3.12-SLIM")

    # and it copies the minesweeper package into the image
    assert any(
        line.strip().upper() == "COPY MINESWEEPER/ MINESWEEPER/"
        for line in text.splitlines()
    )

    # and the entry point and loop modules exist to be copied
    assert (REPO_ROOT / "minesweeper" / "__main__.py").is_file()
    assert (REPO_ROOT / "minesweeper" / "cli" / "loop.py").is_file()


def test_cli_infra_004_1_s1c_given_play_dockerfile_when_run_then_cmd_no_pytest():
    # GIVEN the playable image is defined by Dockerfile.play
    text = PLAY_DOCKERFILE.read_text()

    # WHEN the playable image is built and run
    # THEN its exec-form ENTRYPOINT launches the game as python -m minesweeper,
    # so extra `docker run` args (e.g. --rows 3) are appended to that command
    assert _dockerfile_instruction(PLAY_DOCKERFILE, "ENTRYPOINT") == [
        "python",
        "-m",
        "minesweeper",
    ]

    # and it installs no test dependency: no pytest, no pip, no requirements
    lowered = text.lower()
    assert "pytest" not in lowered
    assert "pip install" not in lowered
    assert "requirements.txt" not in lowered


def test_cli_be_004_1_s1a_given_control_verbs_when_parsed_then_control_values():
    # GIVEN CommandParser.parse recognises restart/quit case-insensitively
    # and Restart/Quit are control value objects

    # WHEN parsing restart, RESTART, and quit
    restart_lower = CommandParser.parse("restart")
    restart_upper = CommandParser.parse("RESTART")
    quit_verb = CommandParser.parse("quit")

    # THEN they are exactly Restart(), Restart(), Quit() — never a parse error
    assert restart_lower == Restart()
    assert restart_upper == Restart()
    assert quit_verb == Quit()
    assert not isinstance(restart_lower, CommandParseError)
    assert not isinstance(restart_upper, CommandParseError)
    assert not isinstance(quit_verb, CommandParseError)


def test_cli_be_004_1_s1b_given_quit_when_handled_then_exit_signal_state_unchanged():
    # GIVEN a GameSession(3, 3, 1, 42) with its opening GameState
    session = GameSession(3, 3, 1, 42)
    opening = session.state

    # WHEN the pure controller handles Quit()
    state, message, should_exit = session.handle(Quit())

    # THEN it signals exit with no message and the state stays unchanged
    assert should_exit is True
    assert message is None
    assert state == session.state == opening


def test_cli_be_004_1_s1c_given_loop_module_when_inspected_then_no_stream_or_file():
    # GIVEN the loop module source and a fresh session
    source = (REPO_ROOT / "minesweeper" / "cli" / "loop.py").read_text()
    session = GameSession(3, 3, 1, 42)

    # THEN the module touches no file and no terminal globals at import time
    assert "open(" not in source
    assert "sys.stdin" not in source
    assert "sys.stdout" not in source

    # and the session exposes no stream attribute
    assert not hasattr(session, "stream")
    assert not hasattr(session, "stream_in")
    assert not hasattr(session, "stream_out")


def test_cli_be_004_1_s2a_given_fresh_session_when_reveal_then_engine_state():
    # GIVEN a fresh GameSession(3, 3, 1, 42) whose opening state is new_game
    session = GameSession(3, 3, 1, 42)
    initial = session.state
    assert initial == new_game(3, 3, 1, 42)
    assert initial.board.at(0, 1) == "*"
    assert _visibility_grid(initial) == [["hidden"] * 3 for _ in range(3)]

    # WHEN the controller handles Reveal(0, 0)
    state, message, should_exit = session.handle(Reveal(0, 0))

    # THEN it matches GameEngine.apply for the same action
    assert state == GameEngine.apply(initial, Reveal(0, 0))
    assert state.visibility_at(0, 0) == "revealed"
    assert state.status == "playing"
    assert message is None
    assert should_exit is False


def test_cli_be_004_1_s2b_given_revealed_session_when_restart_then_initial_board():
    # GIVEN a session after one reveal, with the opening state captured
    session = GameSession(3, 3, 1, 42)
    initial = session.state
    session.handle(Reveal(0, 0))

    # WHEN the controller handles Restart()
    state, message, should_exit = session.handle(Restart())

    # THEN seed 42 rebuilds the identical opening board
    assert state == initial
    assert _visibility_grid(state) == [["hidden"] * 3 for _ in range(3)]
    assert state.status == "playing"
    assert message is None
    assert should_exit is False


def test_cli_be_004_1_s2c_given_out_of_bounds_when_reveal_then_nonfatal_message():
    # GIVEN a fresh 3x3 session and its current visibility grid
    session = GameSession(3, 3, 1, 42)
    before = _visibility_grid(session.state)

    # WHEN the controller handles Reveal(5, 5) outside the 3x3 board
    state, message, should_exit = session.handle(Reveal(5, 5))

    # THEN it stays alive with an invalid-move message and unchanged grid
    assert should_exit is False
    assert message is not None
    assert message.startswith("invalid move:")
    assert "(5, 5)" in message
    assert _visibility_grid(state) == before


def test_cli_fe_004_1_s1_given_scripted_input_when_run_then_17_lines_zero(capsys):
    # GIVEN a fresh 3x3 session and captured streams with a scripted session
    session = GameSession(3, 3, 1, 42)
    stream_in = io.StringIO("reveal 0 0\nrestart\njunk\nquit\n")
    stream_out = io.StringIO()

    # WHEN GameLoop.run drives the session from stream_in to stream_out
    exit_code = GameLoop.run(session, stream_in=stream_in, stream_out=stream_out)

    # THEN it returns exactly 0, no exception propagates, and stderr is empty
    assert exit_code == 0
    assert capsys.readouterr().err == ""

    # and stdout is exactly the opening board, the revealed board, the
    # restarted board, the invalid-command line, and the re-rendered board
    header = "Minesweeper 3x3 · 1 mine · status: playing"
    assert stream_out.getvalue().splitlines() == [
        header,
        "...",
        "...",
        "...",
        header,
        "1..",
        "...",
        "...",
        header,
        "...",
        "...",
        "...",
        "invalid command: unknown command: 'junk'",
        header,
        "...",
        "...",
        "...",
    ]

    # and the restart board is identical to the opening board (all hidden),
    # while quit adds no board and no line of its own
    lines = stream_out.getvalue().splitlines()
    assert lines[8:12] == lines[0:4]


def test_game_fe_003_1_s1_given_session_when_flag_twice_then_f_shown_then_removed():
    # GIVEN a seeded 3x3 session (mine at (0,1)) and stdin "f 0 1", "f 0 1", "quit"
    session = GameSession(rows=3, cols=3, mines=1, seed=42)
    stdin = io.StringIO("f 0 1\nf 0 1\nquit\n")
    stdout = io.StringIO()

    # WHEN the loop runs to completion
    exit_code = GameLoop.run(session, stdin, stdout)

    # THEN it returns 0 and renders three boards (opening, flagged, unflagged)
    assert exit_code == 0
    lines = stdout.getvalue().splitlines()
    boards = [
        lines[i + 1 : i + 4]
        for i, ln in enumerate(lines)
        if ln.startswith("Minesweeper")
    ]
    assert len(boards) == 3
    opening, flagged, unflagged = boards

    # AND the flagged board shows F at (0,1) and every other cell hidden
    assert opening == ["...", "...", "..."]
    assert flagged == [".F.", "...", "..."]

    # AND the second flag removes it again
    assert unflagged == opening

    # AND nothing was revealed and the game is still playing
    status_lines = [ln for ln in lines if ln.startswith("Minesweeper")]
    assert all("status: playing" in ln for ln in status_lines)
    assert session.state.status == "playing"
