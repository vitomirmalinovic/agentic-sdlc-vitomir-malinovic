"""GameLoop: interactive render -> read -> parse -> apply -> render session.

CLI-STORY-004 presentation driver. ``GameSession`` is the pure controller
(one parsed command becomes a state transition, a restart, or an exit
signal); ``GameLoop`` feeds it lines from an injected stream and writes
the rendered board back to an injected stream.  No terminal globals, no
randomness outside the seed passed to ``new_game``.
"""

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
    def run(session: GameSession, stream_in: IO[str], stream_out: IO[str]) -> int:
        """Drive *session* from *stream_in* to *stream_out*; return exit code 0."""
        Renderer.print_board(session.state, out=stream_out)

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
                state, message, _should_exit = session.handle(action)
                if message is not None:
                    stream_out.write(f"{message}\n")

            Renderer.print_board(session.state, out=stream_out)

        return 0
