"""Acceptance test for CLI-STORY-004: reveal a cell, then quit."""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_cli_story_004_s1_given_reveal_0_0_then_quit_then_exact_board_exit_0():
    # GIVEN the process is started as a subprocess of
    # python -m minesweeper --rows 3 --cols 3 --mines 1 --seed 42,
    # whose seed puts the only mine at (0, 1), and stdin supplies exactly
    # the two lines "reveal 0 0" and "quit"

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
        input="reveal 0 0\nquit\n",
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )

    # THEN the process exits with code 0 and writes nothing to stderr
    assert result.returncode == 0
    assert result.stderr == ""

    # THEN stdout is exactly the opening board (header + 3 hidden rows) and
    # the board after reveal 0 0 (header + its hint "1" + 2 hidden rows);
    # quit adds no line of its own
    assert result.stdout.splitlines() == [
        "Minesweeper 3x3 · 1 mine · status: playing",
        "...",
        "...",
        "...",
        "Minesweeper 3x3 · 1 mine · status: playing",
        "1..",
        "...",
        "...",
    ]
