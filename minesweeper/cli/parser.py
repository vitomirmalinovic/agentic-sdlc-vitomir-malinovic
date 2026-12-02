"""CommandParser: pure text -> Action translation (CLI-STORY-003).

Grammar: ``verb row col`` with verb ``reveal|r|flag|f`` (case-insensitive)
and two non-negative integers.  Every malformed line is returned as a
``CommandParseError`` value — ``parse`` never raises (Q5.1, §8.2).
"""

from minesweeper.game.engine import Flag, Reveal

__all__ = ["CommandParseError", "CommandParser", "Quit", "Restart"]

_VERBS: dict[str, type[Reveal] | type[Flag]] = {
    "reveal": Reveal,
    "r": Reveal,
    "flag": Flag,
    "f": Flag,
}


class Restart:
    """Control command: rebuild the board with the same configuration."""

    def __repr__(self) -> str:
        return "Restart()"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Restart)

    def __hash__(self) -> int:
        return hash("Restart")


class Quit:
    """Control command: stop the interactive loop."""

    def __repr__(self) -> str:
        return "Quit()"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Quit)

    def __hash__(self) -> int:
        return hash("Quit")


class CommandParseError:
    """Value object carrying the reason a player command was rejected."""

    def __init__(self, message: str) -> None:
        self.message = message

    def __repr__(self) -> str:
        return f"CommandParseError({self.message!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CommandParseError):
            return self.message == other.message
        return NotImplemented

    def __hash__(self) -> int:
        return hash(("CommandParseError", self.message))


class CommandParser:
    """Parses one command line into a Reveal, a Flag, or a CommandParseError."""

    @staticmethod
    def parse(line: str) -> Reveal | Flag | Restart | Quit | CommandParseError:
        """Translate *line* into an Action, a control value, or an error.

        The parser knows nothing about boards, bounds, or game state —
        bounds checking is the domain's job (§8.3, defense in depth).
        """
        tokens = line.split()

        if not tokens:
            return CommandParseError("empty command")

        verb = tokens[0].lower()

        if verb == "restart":
            return Restart()
        if verb == "quit":
            return Quit()

        action_cls = _VERBS.get(verb)

        if action_cls is None:
            return CommandParseError(f"unknown command: '{tokens[0]}'")

        if len(tokens) != 3:
            return CommandParseError(f"expected two integer arguments after '{verb}'")

        for token in tokens[1:]:
            try:
                value = int(token)
            except ValueError:
                return CommandParseError(f"invalid argument: '{token}'")
            if value < 0:
                return CommandParseError(f"invalid argument: '{token}'")

        return action_cls(int(tokens[1]), int(tokens[2]))
