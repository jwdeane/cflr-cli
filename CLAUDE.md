# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Environment

This is a Python CLI project requiring Python >=3.11. Use `uv` for Python management per global instructions.

## Project Structure

- `cli/` - Main Python package directory
- `cli/cflr/` - Core CLI package with Typer-based command structure
- `cli/cflr/cli.py` - Main CLI entry point using Typer
- `cli/cflr/sso.py` - SSO management commands for Cloudflare Enterprise
- `cli/pyproject.toml` - Project configuration with dependencies

## Common Commands

### Development Setup
```bash
# Install for development (editable install)
python -m pip install -e "cli/[dev]"

# Run CLI
cflr --help
python -m cflr --help
python cli/cflr/cli.py --help
```

### Code Quality
```bash
# Lint and format
ruff check cli/
black cli/

# Run tests
pytest cli/
```

### Build and Package
```bash
cd cli/
python -m build
```

## Architecture

The CLI is built using Typer framework with a modular command structure:

- **Main CLI app** (`cli.py`): Central Typer app that aggregates sub-commands
- **Command modules**: Each major feature (like SSO) is a separate Typer sub-app
- **Authentication**: Uses Cloudflare Global API Key via environment variables
- **Dependencies**: httpx for HTTP requests, questionary for interactive prompts, rich for formatted output

### SSO Module
Manages Cloudflare Enterprise SSO email domain configurations via undocumented API endpoint `/accounts/:account_id/sso/v2/connectors`. Provides list/enable/disable functionality for SSO domains.

## Environment Variables

Required for SSO commands:
- `CLOUDFLARE_EMAIL` - Cloudflare account email
- `CLOUDFLARE_API_KEY` - Global API key (legacy authentication)

## Development Guidelines

### Code Quality Requirements
- ALWAYS run `just check` (or equivalent lint + format + test commands) before any commit
- All code must pass linting, formatting, and tests before being committed
- Fix any code quality issues immediately - never commit with failing checks
- Use `just lint-fix` and `just format` to automatically fix issues when possible

### Documentation Requirements
- ALWAYS update the README.md when adding new functionality or commands
- Include usage examples, API endpoints, and explanations of why the feature is useful
- Document any new environment variables or configuration requirements
- Update help text and command descriptions to be clear and comprehensive

### Git Workflow
- All changes must follow atomic commits - each commit should contain a complete, self-contained change
- Use Conventional Commit messages for clear commit history
- Ensure codebase remains in working state after each commit
- Run code quality checks before every commit (never skip this step)

## Deployment

GitHub Actions workflow publishes to PyPI on tag pushes. Working directory is set to `./cli` for all build operations.