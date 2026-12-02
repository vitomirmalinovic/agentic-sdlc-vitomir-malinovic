"""Tests for CLI-FE-001.1: argument parsing — ``python -m minesweeper``."""

import subprocess
import sys
from pathlib import Path

from minesweeper.__main__ import build_parser

REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Run ``python -m minesweeper`` with *args* from the repo root."""
    return subprocess.run(
        [sys.executable, "-m", "minesweeper", *args],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )


def test_cli_fe_001_1_s1a_given_parser_when_no_options_then_defaults():
    # GIVEN the argparse parser of minesweeper.__main__
    parser = build_parser()

    # WHEN no options are supplied
    args = parser.parse_args([])

    # THEN the four integer defaults are rows=9, cols=9, mines=10, seed=42
    assert (args.rows, args.cols, args.mines, args.seed) == (9, 9, 10, 42)


def test_cli_fe_001_1_s1b_given_options_when_run_then_header_and_hidden_grid():
    # GIVEN a 3x3 board with 1 mine and seed 42 requested on the CLI
    # WHEN python -m minesweeper runs as a subprocess with all four options
    result = _run_cli("--rows", "3", "--cols", "3", "--mines", "1", "--seed", "42")

    # THEN it exits 0, prints the header, then exactly three "..." grid lines
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert lines[0] == "Minesweeper 3x3 · 1 mine · status: playing"
    assert lines[1:] == ["...", "...", "..."]


def test_cli_fe_001_1_s1c_given_no_options_when_run_then_default_header():
    # GIVEN the CLI invoked without any options
    # WHEN python -m minesweeper runs as a subprocess
    result = _run_cli()

    # THEN it exits 0 and prints the 9x9, 10-mine default header
    assert result.returncode == 0
    assert (
        result.stdout.splitlines()[0] == "Minesweeper 9x9 · 10 mines · status: playing"
    )


def test_cli_fe_001_1_s1d_given_invalid_rows_when_run_then_error_names_value():
    # GIVEN a non-integer value for --rows
    # WHEN python -m minesweeper --rows x runs as a subprocess
    result = _run_cli("--rows", "x")

    # THEN it exits non-zero and the argparse error names --rows and 'x'
    assert result.returncode != 0
    assert "--rows" in result.stderr
    assert "'x'" in result.stderr


def test_cli_fe_001_1_s1e_given_help_when_run_then_usage_lists_all_options():
    # GIVEN the CLI invoked with --help
    # WHEN python -m minesweeper --help runs as a subprocess
    result = _run_cli("--help")

    # THEN it exits 0 and the usage text lists all four options
    assert result.returncode == 0
    assert "--rows" in result.stdout
    assert "--cols" in result.stdout
    assert "--mines" in result.stdout
    assert "--seed" in result.stdout
