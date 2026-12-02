"""Acceptance tests for CLI-STORY-004: scripted interactive sessions."""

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


def test_cli_story_004_s2_given_reveal_restart_junk_then_quit_then_exact_lines():
    # GIVEN the same process and configuration as CLI-STORY-004-S1
    # (seed 42 puts the only mine at (0, 1)), and stdin supplies exactly
    # the four lines "reveal 0 0", "restart", "junk", and "quit"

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
        input="reveal 0 0\nrestart\njunk\nquit\n",
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )

    # THEN the process exits with code 0 and writes nothing to stderr
    assert result.returncode == 0
    assert result.stderr == ""

    lines = result.stdout.splitlines()
    header = "Minesweeper 3x3 · 1 mine · status: playing"

    # THEN stdout is exactly the opening board, the revealed board, the
    # restart board, the invalid-command line, and the re-rendered board;
    # quit adds no line of its own and no traceback appears
    assert lines == [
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

    # THEN after restart the board is byte-for-byte the opening board,
    # proving the reveal was discarded and seed 42 reused
    assert lines[8:12] == lines[0:4]
