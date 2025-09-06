# Default recipe - shows help
default:
    @just --list

# Development setup recipes
setup:
    #!/usr/bin/env bash
    echo "Setting up development environment..."
    cd cli
    uv sync --group dev
    echo "✓ Dependencies installed"

install:
    #!/usr/bin/env bash
    echo "Installing cflr CLI in development mode..."
    cd cli
    uv sync --group dev
    echo "✓ CLI installed (run 'cflr --help' to test)"

# Testing recipes
test:
    #!/usr/bin/env bash
    echo "Running tests..."
    cd cli
    uv run pytest tests/ -v

test-watch:
    #!/usr/bin/env bash
    echo "Running tests in watch mode..."
    cd cli
    uv run pytest tests/ -v --tb=short -q --disable-warnings -f

test-coverage:
    #!/usr/bin/env bash
    echo "Running tests with coverage..."
    cd cli
    uv run pytest tests/ --cov=cflr --cov-report=html --cov-report=term-missing

# Code quality recipes
lint:
    #!/usr/bin/env bash
    echo "Running linter..."
    cd cli
    uv run ruff check .

lint-fix:
    #!/usr/bin/env bash
    echo "Running linter with auto-fix..."
    cd cli
    uv run ruff check --fix .

format:
    #!/usr/bin/env bash
    echo "Formatting code..."
    cd cli
    uv run black .

format-check:
    #!/usr/bin/env bash
    echo "Checking code formatting..."
    cd cli
    uv run black --check .

# Combined quality check
check: lint format-check test
    @echo "✓ All quality checks passed!"

# CLI testing recipes
cli-help:
    #!/usr/bin/env bash
    echo "Testing CLI help..."
    cd cli
    uv run cflr --help

cli-sso-help:
    #!/usr/bin/env bash
    echo "Testing SSO help..."
    cd cli
    uv run cflr sso --help

# Build and package recipes
build:
    #!/usr/bin/env bash
    echo "Building package..."
    cd cli
    uv run python -m build

build-clean: clean build
    @echo "✓ Clean build completed"

clean:
    #!/usr/bin/env bash
    echo "Cleaning build artifacts..."
    cd cli
    rm -rf build/
    rm -rf dist/
    rm -rf *.egg-info/
    rm -rf .pytest_cache/
    rm -rf htmlcov/
    rm -rf .coverage
    find . -type d -name __pycache__ -exec rm -rf {} +
    echo "✓ Cleaned"

# Development utility recipes
dev-shell:
    #!/usr/bin/env bash
    echo "Starting development shell with uv..."
    cd cli
    uv shell

sync:
    #!/usr/bin/env bash
    echo "Syncing dependencies..."
    cd cli
    uv sync

sync-dev:
    #!/usr/bin/env bash
    echo "Syncing with dev dependencies..."
    cd cli
    uv sync --group dev

update:
    #!/usr/bin/env bash
    echo "Updating dependencies..."
    cd cli
    uv lock --upgrade

# Git helpers
commit message: check
    #!/usr/bin/env bash
    echo "Running checks before commit..."
    if just check; then
        git add .
        git commit -m "{{ message }}"
        echo "✓ Committed successfully"
    else
        echo "❌ Checks failed - commit aborted"
        exit 1
    fi

# Docker recipes (if needed in future)
# docker-build:
#     docker build -t cflr-cli .

# Release helpers
release-check: clean check build
    #!/usr/bin/env bash
    echo "Release readiness check..."
    cd cli
    echo "✓ Package builds successfully"
    echo "✓ All tests pass"
    echo "✓ Code quality checks pass"
    echo "Ready for release!"

# Environment validation
check-env:
    #!/usr/bin/env bash
    echo "Checking environment setup..."
    if command -v uv >/dev/null 2>&1; then
        echo "✓ uv is installed"
    else
        echo "❌ uv is not installed"
        exit 1
    fi

    if [ -f "cli/pyproject.toml" ]; then
        echo "✓ pyproject.toml found"
    else
        echo "❌ pyproject.toml not found"
        exit 1
    fi

    echo "✓ Environment looks good"

# Quick development workflow
dev: setup lint-fix format test
    @echo "✓ Development workflow complete"

# Pre-commit workflow
pre-commit: lint-fix format test
    @echo "✓ Pre-commit checks passed"
