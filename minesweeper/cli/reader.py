"""Reader: feeds stdin lines to the CommandParser (CLI-FE-003.1).

Reads one line at a time from any file-like stream, parses each stripped
line via ``CommandParser.parse``, and yields the resulting Reveal / Flag /
CommandParseError values.  The loop stops cleanly at EOF (an empty
``readline()``); a bad line is reported as a value, never an exception
(Q5.1, §8.2).  No game state, no prints.
"""

from collections.abc import Iterator
from typing import IO

from minesweeper.cli.parser import CommandParseError, CommandParser
from minesweeper.game.engine import Flag, Reveal

__all__ = ["read_actions"]


def read_actions(stream: IO[str]) -> Iterator[Reveal | Flag | CommandParseError]:
    """Yield one parse result per line of *stream*, stopping at EOF.

    Pure with respect to the game: reads only the stream, writes nothing.
    """
    while True:
        line = stream.readline()
        if line == "":  # EOF
            return
        yield CommandParser.parse(line.strip())
