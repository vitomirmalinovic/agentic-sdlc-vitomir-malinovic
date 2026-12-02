Usage
=====

Everything runs through one script, ``scripts/run.sh``, which uses Docker
(or a local Python 3.12 when Docker is not available).

.. code-block:: bash

   git clone https://github.com/vitomirmalinovic/agentic-sdlc-vitomir-malinovic.git
   cd agentic-sdlc-vitomir-malinovic
   ./scripts/run.sh setup     # check tools, build the images
   ./scripts/run.sh test      # run the full pytest suite
   ./scripts/run.sh play      # play (9x9, 10 mines)
   ./scripts/run.sh docs      # build this documentation
   ./scripts/run.sh all       # setup + test + docs

Options are passed through to the game::

   ./scripts/run.sh play --rows 16 --cols 16 --mines 40 --seed 7

Commands
--------

==================  ==============================================
``r ROW COL``       reveal a cell (``reveal`` also works)
``f ROW COL``       flag / unflag a cell (``flag`` also works)
``restart``         new game with the same size, mines and seed
``quit``            leave the game
==================  ==============================================

Rows and columns are counted from ``0``. The same ``--seed`` always gives
the same board.

Difficulties and best times
---------------------------

``9x9/10`` is *beginner*, ``16x16/40`` *intermediate*, ``16x30/99``
*expert*; any other size is stored as ``custom-RxC-M``. The fastest win per
difficulty is kept in ``~/.local/share/minesweeper/scores.json`` (override
with ``MINESWEEPER_SCORES``). A missing or broken file never stops the game.
