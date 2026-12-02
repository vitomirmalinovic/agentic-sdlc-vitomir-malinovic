"""Entry point: ``python -m minesweeper`` — run the interactive game loop.

Parses --rows/--cols/--mines/--seed (argparse only, defaults 9x9, 10
mines, seed 42), builds a ``GameSession`` via ``cli.setup.new_game``, and
hands it to ``GameLoop.run`` over stdin/stdout (CLI-STORY-004).

On startup, loads the best-time records from the score file via
``ScoreAdapter.load`` (ADR-006: optional, graceful degradation — a missing
or corrupt file is silently ignored and returns {}) and hands them to the
loop, which shows them and records a new best time after a win
(SCORE-STORY-001). The file defaults to
``~/.local/share/minesweeper/scores.json`` (§7.4) and can be overridden with
the ``MINESWEEPER_SCORES`` environment variable.
"""

import argparse
import os
import sys
from pathlib import Path

from minesweeper.board.errors import InvalidBoardConfig
from minesweeper.cli.loop import GameLoop, GameSession
from minesweeper.score.adapter import ScoreAdapter

#: Difficulty presets (glossary §12.1): a Presentation concept (D8).
_PRESETS: dict[tuple[int, int, int], str] = {
    (9, 9, 10): "beginner",
    (16, 16, 40): "intermediate",
    (16, 30, 99): "expert",
}


def difficulty_name(rows: int, cols: int, mines: int) -> str:
    """Return the preset name for a board config, or ``custom-RxC-M``."""
    return _PRESETS.get((rows, cols, mines), f"custom-{rows}x{cols}-{mines}")


def score_path() -> Path:
    """Return the score file path (``MINESWEEPER_SCORES`` overrides §7.4)."""
    override = os.environ.get("MINESWEEPER_SCORES")
    if override:
        return Path(override)
    return Path.home() / ".local" / "share" / "minesweeper" / "scores.json"


def build_parser() -> argparse.ArgumentParser:
    """Return the CLI parser: four integer options with default game config."""
    parser = argparse.ArgumentParser(
        prog="minesweeper",
        description="Start a Minesweeper game and print the initial board.",
    )
    parser.add_argument("--rows", type=int, default=9, help="board rows")
    parser.add_argument("--cols", type=int, default=9, help="board columns")
    parser.add_argument("--mines", type=int, default=10, help="mine count")
    parser.add_argument("--seed", type=int, default=42, help="board seed")
    return parser


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run the CLI with *argv* (defaults to ``sys.argv[1:]``).

    Returns:
        0 on success; 1 on an invalid configuration (message on stderr).
    """
    args = _parse_args(argv)
    try:
        session = GameSession(args.rows, args.cols, args.mines, args.seed)
    except (InvalidBoardConfig, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    path = score_path()
    scores = ScoreAdapter.load(path)  # {} if the file is missing or corrupt
    return GameLoop.run(
        session,
        sys.stdin,
        sys.stdout,
        score_adapter=ScoreAdapter,
        score_path=path,
        scores=scores,
        difficulty=difficulty_name(args.rows, args.cols, args.mines),
    )


if __name__ == "__main__":
    raise SystemExit(main())
