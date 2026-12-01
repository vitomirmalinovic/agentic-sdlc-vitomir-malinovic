"""Tests for CLI-INFRA-001.1: new_game factory — initial GameState."""

import subprocess
import sys
from pathlib import Path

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
