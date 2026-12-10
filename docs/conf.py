"""Sphinx configuration for the Minesweeper agentic-SDLC kata."""

import sys
from pathlib import Path

# Repo root on sys.path so autodoc can import the ``minesweeper`` package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# -- Project information -----------------------------------------------------
project = "Minesweeper — Agentic SDLC"
copyright = "2026, Vitomir Malinovic"  # noqa: A001
author = "Vitomir Malinovic"
release = "1.0.0"

# -- General configuration ---------------------------------------------------
extensions = [
    "sphinx_wagtail_theme",
    "myst_parser",
    "sphinx_new_tab_link",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

new_tab_link_show_external_link_icon = True

source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "requirements.txt"]

autodoc_member_order = "bysource"
autodoc_default_options = {"members": True, "show-inheritance": True}

# -- Options for HTML output -------------------------------------------------
html_theme = "sphinx_wagtail_theme"

html_theme_options = {
    "project_name": "Minesweeper — Agentic SDLC",
    "github_url": "https://github.com/vitomirmalinovic/agentic-sdlc-vitomir-malinovic/",
    "footer_links": "",
}

html_show_copyright = True
html_last_updated_fmt = "%b %d, %Y"
html_show_sphinx = False

# -- MyST Parser configuration -----------------------------------------------
myst_enable_extensions = ["colon_fence", "deflist", "tasklist"]
myst_heading_anchors = 3
suppress_warnings = ["myst.header", "myst.xref_missing", "ref.any", "ref.python"]
