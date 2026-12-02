Minesweeper — Agentic SDLC
==========================

A terminal Minesweeper game built end to end by a team of AI agents
(git, architecture, requirements, CI/CD, TDD/BDD and an orchestrator),
one SDLC phase per course module.

* **Domain core** — ``minesweeper.board`` and ``minesweeper.game``: pure,
  deterministic, no I/O.
* **Presentation** — ``minesweeper.cli``: parser, renderer and game loop.
* **Storage adapter** — ``minesweeper.score``: optional best-time JSON file.

.. toctree::
   :maxdepth: 2
   :caption: Guide

   usage

.. toctree::
   :maxdepth: 1
   :caption: Architecture (arc42)
   :glob:

   architecture/*

.. toctree::
   :maxdepth: 1
   :caption: User stories
   :glob:

   stories/*

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
