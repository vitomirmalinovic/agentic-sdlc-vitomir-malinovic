"""Acceptance test for CLI-STORY-001: start a new game."""

import subprocess
import sys
from pathlib import Path

from minesweeper.cli.setup import new_game

REPO_ROOT = Path(__file__).resolve().parents[2]


def _mine_positions(board):
    return {
        (r, c)
        for r in range(board.rows)
        for c in range(board.cols)
        if board.at(r, c) == "*"
    }


def _neighbour_mine_count(board, row, col):
    total = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = row + dr, col + dc
            if (
                0 <= nr < board.rows
                and 0 <= nc < board.cols
                and board.at(nr, nc) == "*"
            ):
                total += 1
    return total


def test_cli_story_001_s1_given_new_game_when_seeded_then_reproducible_initial_state():
    # GIVEN new_game is imported from minesweeper.cli.setup

    # WHEN new_game(3, 3, 1, 42) is called
    state = new_game(3, 3, 1, 42)

    # THEN the board dimensions are (3, 3)
    assert state.dimensions == (3, 3)

    # THEN the board contains exactly one "*" cell
    mines = _mine_positions(state.board)
    assert len(mines) == 1

    # THEN the hints grid is consistent: mine cells hold "*", every safe
    # cell holds a single digit "0"-"8" equal to its neighbour mine count
    for r in range(state.dimensions[0]):
        for c in range(state.dimensions[1]):
            hint = state.hints.at(r, c)
            if state.board.at(r, c) == "*":
                assert hint == "*"
            else:
                assert hint in "012345678"
                assert hint == str(_neighbour_mine_count(state.board, r, c))

    # THEN all 9 cells are hidden and the status is playing
    hidden = [
        state.visibility_at(r, c)
        for r in range(state.dimensions[0])
        for c in range(state.dimensions[1])
        if state.visibility_at(r, c) == "hidden"
    ]
    assert len(hidden) == 9
    assert state.status == "playing"

    # WHEN the same seed is used again, then a different seed is used
    state_again = new_game(3, 3, 1, 42)
    state_seed_7 = new_game(3, 3, 1, 7)

    # THEN the second seed-42 state equals the first
    assert state_again == state

    # THEN the seed-7 mine position differs from the seed-42 board
    assert _mine_positions(state_seed_7.board) != mines


def test_cli_story_001_s2_given_cli_args_when_run_then_exact_initial_board_stdout():
    # GIVEN the process is started as a subprocess of
    # python -m minesweeper --rows 3 --cols 3 --mines 1 --seed 42

    # WHEN the subprocess runs to completion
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

    # THEN the process exits with code 0
    assert result.returncode == 0

    # THEN stdout is exactly the header followed by three 3-char hidden lines
    assert result.stdout.splitlines() == [
        "Minesweeper 3x3 · 1 mine · status: playing",
        "...",
        "...",
        "...",
    ]
