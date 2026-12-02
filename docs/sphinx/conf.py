"""Sphinx configuration for the Minesweeper agentic-SDLC project."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

project = "Minesweeper — Agentic SDLC"
author = "Vitomir Malinovic"
copyright = "2026, Vitomir Malinovic"  # noqa: A001

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "myst_parser",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build", "requirements.txt"]

autodoc_member_order = "bysource"
autodoc_default_options = {"members": True, "show-inheritance": True}

myst_heading_anchors = 3
suppress_warnings = ["myst.header", "myst.xref_missing", "ref.any", "ref.python"]

html_theme = "furo"
html_title = "Minesweeper — Agentic SDLC"
