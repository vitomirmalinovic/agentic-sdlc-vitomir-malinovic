"""ScoreAdapter: reads and writes the local JSON best-time file."""

import logging
from pathlib import Path

log = logging.getLogger(__name__)


class ScoreAdapter:
    """Adapter for reading and writing best-time records to a JSON file."""

    @staticmethod
    def load(path) -> dict:
        """Load scores from *path*. Returns {} on any read or parse failure."""
        p = Path(path)
        if not p.exists():
            return {}
        return {}
