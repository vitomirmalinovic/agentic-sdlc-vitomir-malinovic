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
   :caption: Overview:

   README
   usage

.. toctree::
   :maxdepth: 2
   :caption: Architecture:

   architecture/01-introduction-and-goals
   architecture/02-constraints
   architecture/03-context-and-scope
   architecture/04-solution-strategy
   architecture/05-building-block-view
   architecture/06-runtime-view
   architecture/07-deployment-view
   architecture/08-cross-cutting-concepts
   architecture/09-architecture-decisions
   architecture/10-quality-requirements
   architecture/11-risks-and-technical-debts
   architecture/12-glossary

.. toctree::
   :maxdepth: 2
   :caption: User Stories:

   user-stories/README
   user-stories/board
   user-stories/game
   user-stories/cli
   user-stories/score

.. toctree::
   :maxdepth: 2
   :caption: Reference:

   api

Indices and tables
==================

* :ref:`genindex`
* :ref:`search`
