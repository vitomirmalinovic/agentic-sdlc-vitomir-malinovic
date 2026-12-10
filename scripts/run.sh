#!/usr/bin/env bash
# One entry point for a fresh machine: setup, tests, play, docs.
#
#   ./scripts/run.sh setup        check tools, build the Docker images
#   ./scripts/run.sh test         run the full pytest suite
#   ./scripts/run.sh play [ARGS]  play; ARGS go to the game (--rows 16 ...)
#   ./scripts/run.sh docs         build the Sphinx HTML docs
#   ./scripts/run.sh all          setup + test + docs
#
# Uses Docker when it is available (no Python needed on the host). Without
# Docker it falls back to a local Python 3.12+ in .venv-run/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TEST_IMAGE="kata-tests"
PLAY_IMAGE="minesweeper-play"
DOCS_OUT="docs/_build/html"
SCORES_DIR="${HOME}/.local/share/minesweeper"
VENV="$ROOT/.venv-run"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }

# --- choose a backend -------------------------------------------------------
DOCKER=()
if command -v docker >/dev/null 2>&1; then
    if docker info >/dev/null 2>&1; then
        DOCKER=(docker)
    elif sudo -n docker info >/dev/null 2>&1 || sudo docker info >/dev/null 2>&1; then
        DOCKER=(sudo docker)
    fi
fi

find_python() {
    local py
    for py in python3.13 python3.12 python3; do
        if command -v "$py" >/dev/null 2>&1 &&
            "$py" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
            echo "$py"
            return 0
        fi
    done
    return 1
}

local_venv() {
    local py
    py="$(find_python)" || fail "Neither Docker nor Python 3.12+ is available. Install Docker: https://docs.docker.com/engine/install/"
    if [ ! -x "$VENV/bin/python" ]; then
        info "Creating $VENV with $py"
        "$py" -m venv "$VENV"
    fi
    "$VENV/bin/pip" install -q -r requirements.txt -r docs/requirements.txt
}

# --- commands ---------------------------------------------------------------
cmd_setup() {
    if [ ${#DOCKER[@]} -gt 0 ]; then
        info "Docker found (${DOCKER[*]}); building images"
        "${DOCKER[@]}" build -t "$TEST_IMAGE" .
        "${DOCKER[@]}" build -t "$PLAY_IMAGE" -f Dockerfile.play .
    else
        info "Docker not available; using local Python"
        local_venv
    fi
    info "Setup done"
}

cmd_test() {
    if [ ${#DOCKER[@]} -gt 0 ]; then
        "${DOCKER[@]}" build -q -t "$TEST_IMAGE" . >/dev/null
        "${DOCKER[@]}" run --rm "$TEST_IMAGE"
    else
        local_venv
        PYTHONPATH="$ROOT" "$VENV/bin/python" -m pytest tests/ -q
    fi
}

cmd_play() {
    if [ ${#DOCKER[@]} -gt 0 ]; then
        "${DOCKER[@]}" build -q -t "$PLAY_IMAGE" -f Dockerfile.play . >/dev/null
        mkdir -p "$SCORES_DIR"
        chmod 777 "$SCORES_DIR" 2>/dev/null || true
        "${DOCKER[@]}" run --rm -it \
            -v "$SCORES_DIR:/home/player/.local/share/minesweeper" \
            "$PLAY_IMAGE" "$@"
    else
        local_venv
        PYTHONPATH="$ROOT" "$VENV/bin/python" -m minesweeper "$@"
    fi
}

cmd_docs() {
    rm -rf docs/_build && sed 's#](docs/#](#g' README.md > docs/README.md
    if [ ${#DOCKER[@]} -gt 0 ]; then
        "${DOCKER[@]}" run --rm -v "$ROOT:/src" -w /src -u "$(id -u):$(id -g)" \
            -e HOME=/tmp python:3.12-slim sh -c \
            "pip install -q --user --no-warn-script-location --disable-pip-version-check -r docs/requirements.txt &&
             python -m sphinx -b html -q docs $DOCS_OUT"
    else
        local_venv
        "$VENV/bin/python" -m sphinx -b html -q docs "$DOCS_OUT"
    fi
    info "Docs built: $ROOT/$DOCS_OUT/index.html"
    if command -v xdg-open >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
        xdg-open "$DOCS_OUT/index.html" >/dev/null 2>&1 || true
    fi
}

case "${1:-}" in
    setup) cmd_setup ;;
    test) cmd_test ;;
    play) shift; cmd_play "$@" ;;
    docs) cmd_docs ;;
    all) cmd_setup; cmd_test; cmd_docs ;;
    *)
        sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
        exit 1
        ;;
esac
