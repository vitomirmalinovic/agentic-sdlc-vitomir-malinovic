"""Entry point: ``python -m minesweeper`` — start a new game and print it.

Parses --rows/--cols/--mines/--seed (argparse only, defaults 9x9, 10
mines, seed 42), builds the initial GameState via cli.setup.new_game,
and prints the board with Renderer.print_board (CLI-STORY-001).
"""

import argparse
import sys

from minesweeper.board.errors import InvalidBoardConfig
from minesweeper.cli.renderer import Renderer
from minesweeper.cli.setup import new_game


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
        state = new_game(args.rows, args.cols, args.mines, args.seed)
    except (InvalidBoardConfig, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    Renderer.print_board(state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
