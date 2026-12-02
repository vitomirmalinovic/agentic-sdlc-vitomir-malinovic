"""GameLoop: interactive render -> read -> parse -> apply -> render session.

CLI-STORY-004 presentation driver. ``GameSession`` is the pure controller
(one parsed command becomes a state transition, a restart, or an exit
signal); ``GameLoop`` feeds it lines from an injected stream and writes
the rendered board back to an injected stream.  No terminal globals, no
randomness outside the seed passed to ``new_game``.
"""

import time
from contextlib import suppress
from pathlib import Path
from typing import IO

from minesweeper.cli.parser import CommandParseError, CommandParser, Quit, Restart
from minesweeper.cli.renderer import Renderer
from minesweeper.cli.setup import new_game
from minesweeper.game.engine import CellOutOfBoundsError, Flag, GameEngine, Reveal
from minesweeper.game.state import GameState

__all__ = ["GameLoop", "GameSession", "Quit", "Restart"]


class GameSession:
    """Pure controller holding the current state and its configuration.

    ``handle`` turns one parsed command into ``(state, message, should_exit)``
    without touching any stream: control verbs reset or signal exit, and
    domain actions flow through ``GameEngine.apply``; a domain
    ``CellOutOfBoundsError`` becomes a non-fatal ``invalid move: ...``
    message with the state unchanged (§8.2, Q5.1).
    """

    def __init__(self, rows: int, cols: int, mines: int, seed: int) -> None:
        self.rows = rows
        self.cols = cols
        self.mines = mines
        self.seed = seed
        self.state: GameState = new_game(rows, cols, mines, seed)

    def handle(
        self, action: Reveal | Flag | Restart | Quit
    ) -> tuple[GameState, str | None, bool]:
        """Apply one parsed *action* -> ``(state, message, should_exit)``."""
        if isinstance(action, Quit):
            return (self.state, None, True)

        if isinstance(action, Restart):
            self.state = new_game(self.rows, self.cols, self.mines, self.seed)
            return (self.state, None, False)

        try:
            next_state = GameEngine.apply(self.state, action)
        except CellOutOfBoundsError as exc:
            return (self.state, f"invalid move: {exc}", False)

        self.state = next_state
        return (self.state, None, False)


class GameLoop:
    """Renders, reads, parses, applies, and re-renders until quit or EOF."""

    @staticmethod
    def run(
        session: GameSession,
        stream_in: IO[str],
        stream_out: IO[str],
        score_adapter=None,
        score_path: Path | None = None,
        scores: dict | None = None,
        difficulty: str | None = None,
    ) -> int:
        """Drive *session* from *stream_in* to *stream_out*; return exit code 0.

        Optional *score_adapter* and *score_path* are used to persist a best
        time after a win.  *scores* is the current best-times dict (defaults to
        ``{}`` when not supplied) and *difficulty* names the game difficulty.
        Any ``OSError`` from ``score_adapter.save`` is caught here so a
        permission failure never crashes the loop (ADR-006).  The win is
        announced and recorded once, on the transition into ``won``; a
        restart resets the clock.
        """
        scores = dict(scores) if scores is not None else {}
        Renderer.print_board(session.state, out=stream_out)
        if score_adapter is not None and scores:
            stream_out.write(score_adapter.format_best_times(scores) + "\n")
        start_time = time.monotonic()

        while True:
            line = stream_in.readline()
            if line == "":  # EOF
                break

            action = CommandParser.parse(line.strip())

            if isinstance(action, Quit):
                break

            if isinstance(action, CommandParseError):
                stream_out.write(f"invalid command: {action.message}\n")
            else:
                previous_status = session.state.status
                state, message, _should_exit = session.handle(action)
                if message is not None:
                    stream_out.write(f"{message}\n")
                if isinstance(action, Restart):
                    start_time = time.monotonic()

                if state.status == "won" and previous_status != "won":
                    elapsed = time.monotonic() - start_time
                    stream_out.write(f"You won! Time: {elapsed:.1f}s\n")
                    if score_adapter is not None:
                        scores = score_adapter.update_best_time(
                            scores,
                            difficulty if difficulty is not None else "custom",
                            elapsed,
                        )
                        with suppress(OSError):
                            score_adapter.save(score_path, scores)

            Renderer.print_board(session.state, out=stream_out)

        return 0
