# Simple developer recipes. Requires `uv` and `just` installed.

default: test

setup:
    cd cli && UV_CACHE_DIR=.uv-cache uv venv && UV_CACHE_DIR=.uv-cache uv sync --group dev

test:
    cd cli && UV_CACHE_DIR=.uv-cache uv run pytest -q

lint:
    cd cli && UV_CACHE_DIR=.uv-cache uv run ruff check cli

fmt:
    cd cli && UV_CACHE_DIR=.uv-cache uv run black cli

lock:
    cd cli && UV_CACHE_DIR=.uv-cache uv lock

help:
    cd cli && UV_CACHE_DIR=.uv-cache uv run cflr --help

# Pass-through to CLI: `just cflr sso --help`
cflr *ARGS:
    cd cli && UV_CACHE_DIR=.uv-cache uv run cflr {{ARGS}}

