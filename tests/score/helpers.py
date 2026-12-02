"""Shared helpers for the SCORE story and infra tests."""

import os
import subprocess  # nosec B404 - tests drive the real entry point
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_game(score_path: Path, stdin: str, *args: str) -> subprocess.CompletedProcess:
    """Run ``python -m minesweeper`` with the score file at *score_path*."""
    env = {
        **os.environ,
        "PYTHONPATH": str(REPO_ROOT),
        "MINESWEEPER_SCORES": str(score_path),
    }
    return subprocess.run(  # nosec B603 - fixed argv, no shell
        [sys.executable, "-m", "minesweeper", *args],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=env,
        timeout=30,
        check=False,
    )


def winning_moves(rows: int, cols: int, mines: int, seed: int) -> str:
    """Return ``r row col`` lines revealing every safe cell of the seeded board."""
    from minesweeper.cli.setup import new_game

    state = new_game(rows, cols, mines, seed)
    return "".join(
        f"r {r} {c}\n"
        for r in range(rows)
        for c in range(cols)
        if state.board.at(r, c) != "*"
    )
