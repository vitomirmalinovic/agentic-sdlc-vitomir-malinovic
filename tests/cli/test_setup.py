"""Tests for CLI-INFRA-001.1: new_game factory — initial GameState."""

import subprocess
import sys
from pathlib import Path

from minesweeper.board.hints import HintComputer
from minesweeper.cli.setup import new_game

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_cli_infra_001_1_s1b_given_entry_point_when_python_m_then_initial_board():
    # GIVEN minesweeper/__main__.py wiring new_game and Renderer.print_board
    ...

    # WHEN the module runs as a process with explicit options
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "minesweeper",
            "--rows",
            "3",
            "--cols",
            "3",
            "--mines",
            "1",
            "--seed",
            "42",
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )

    # THEN it exits 0 printing the header and three hidden rows
    assert result.returncode == 0
    assert "Minesweeper 3x3 · 1 mine · status: playing" in result.stdout
    assert result.stdout.count("...") >= 3
    grid_lines = [
        line for line in result.stdout.splitlines() if line and set(line) == {"."}
    ]
    assert grid_lines == ["..."] * 3


def test_cli_infra_001_1_s1a_given_cli_package_when_new_game_3317_then_initial():
    # GIVEN the new_game factory in minesweeper.cli.setup
    ...

    # WHEN a 3x3, 1-mine game is started with seed 42
    state = new_game(3, 3, 1, 42)

    # THEN the returned GameState has the requested shape
    rows, cols = state.dimensions
    mines = sum(
        1 for r in range(rows) for c in range(cols) if state.board.at(r, c) == "*"
    )
    hidden = sum(
        1
        for r in range(rows)
        for c in range(cols)
        if state.visibility_at(r, c) == "hidden"
    )
    assert (rows, cols) == (3, 3)
    assert mines == 1
    assert hidden == 9
    assert state.status == "playing"


def test_cli_be_001_1_s1_given_same_seed_when_new_game_twice_then_equal_states():
    """Tests for CLI-BE-001.1: new_game — determinism and shape."""
    # GIVEN new_game composing BoardGenerator, HintComputer, GameState
    ...

    # WHEN a 3x3, 1-mine game is started twice with seed 42
    state = new_game(3, 3, 1, 42)
    state2 = new_game(3, 3, 1, 42)

    # THEN same seed yields an equal GameState, one mine, all hidden,
    # status playing, and hints matching HintComputer.compute
    assert state == state2
    mine_coords = [
        (r, c) for r in range(3) for c in range(3) if state.board.at(r, c) == "*"
    ]
    assert len(mine_coords) == 1
    assert all(
        state.visibility_at(r, c) == "hidden" for r in range(3) for c in range(3)
    )
    assert state.status == "playing"
    assert state.hints == HintComputer.compute(state.board)

    # WHEN a different seed is used
    other = new_game(3, 3, 1, 7)

    # THEN the mine position differs from the seed-42 board
    assert other.board != state.board


def test_cli_be_001_1_s2_given_factory_when_bad_config_then_domain_errors():
    """Tests for CLI-BE-001.1: new_game — configuration errors."""
    import pytest

    from minesweeper.board.errors import InvalidBoardConfig

    # GIVEN new_game imported from minesweeper.cli.setup
    # WHEN 5 mines are requested on a 2x2 (4-cell) board
    # THEN InvalidBoardConfig propagates unchanged from BoardGenerator
    with pytest.raises(InvalidBoardConfig, match="mine count"):
        new_game(2, 2, 5, 42)

    # WHEN rows is zero (non-positive dimension)
    # THEN ValueError names the offending dimension before the domain runs
    with pytest.raises(ValueError, match="rows"):
        new_game(0, 3, 1, 42)

    # WHEN cols is negative
    # THEN ValueError names the offending dimension before the domain runs
    with pytest.raises(ValueError, match="cols"):
        new_game(3, -1, 1, 42)
