"""ScoreAdapter: reads and writes the local JSON best-time file."""

import json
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
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.warning("Score file %s contains invalid JSON; ignoring.", p)
            return {}
        if not isinstance(data, dict):
            log.warning("Score file %s does not contain a JSON object; ignoring.", p)
            return {}
        return data
