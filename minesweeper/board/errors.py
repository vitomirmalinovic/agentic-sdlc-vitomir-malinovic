"""Board domain exceptions (BOARD-STORY-001/002)."""

__all__: tuple[str, ...] = ("InvalidBoardConfig",)


class InvalidBoardConfig(Exception):  # noqa: N818
    """Raised when a board configuration violates a domain invariant."""
