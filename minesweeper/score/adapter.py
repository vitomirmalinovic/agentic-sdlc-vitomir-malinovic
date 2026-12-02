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

    @staticmethod
    def update_best_time(scores: dict, difficulty: str, elapsed: float) -> dict:
        """Return a new scores dict with *elapsed* as *difficulty*'s best time if lower.

        Pure function: does not mutate *scores*. The caller decides when to persist.
        """
        current_best = scores.get(difficulty)
        if current_best is None or elapsed < current_best:
            return {**scores, difficulty: elapsed}
        return dict(scores)

    @staticmethod
    def format_best_times(scores: dict) -> str:
        """Return a human-readable string of best times per difficulty.

        Difficulties are sorted alphabetically. Returns ``'No records yet.'``
        if *scores* is empty.
        """
        if not scores:
            return "No records yet."
        lines = ["Best times:"]
        for difficulty in sorted(scores):
            lines.append(f"  {difficulty}: {scores[difficulty]:.1f}s")
        return "\n".join(lines)

    @staticmethod
    def save(path, data: dict) -> None:
        """Write *data* as JSON to *path*, creating parent dirs. Swallows OSError."""
        p = Path(path)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as exc:
            log.warning("Could not save score file %s: %s", p, exc)
