# `cflr` a Cloudflare Admin CLI

A collection of commands for working with a Cloudflare account.

## Features

- **SSO Management**: Toggle SSO email domains for Enterprise accounts
- **Token Management**: List and delete account-level API tokens with multi-select support

This package authenticates against the [Cloudflare API](https://developers.cloudflare.com/api/) using environment variables. For managing these securely consider the excellent [cf-vault](https://github.com/jacobbednarz/cf-vault) project.

## Quickstart

:warning: Python `>=3.11.x` and [uv](https://github.com/astral-sh/uv) required.

```sh
$ git clone <repository-url>
$ cd cflr-cli-claude/cli
# Install dependencies and sync environment
$ uv sync --group dev
# Run CLI
$ uv run cflr --help
```

### Development Setup

```sh
# Install development dependencies
$ uv sync --group dev
# Run tests
$ uv run pytest
# Run linting and formatting
$ uv run ruff check .
$ uv run black .
```

## Commands

### `$ sso`

- **Enterprise** only.
- API endpoint: `/accounts/:account_id/sso/v2/connectors` (undocumented as of 2024-01-13)
  - Requires [Global API Key](https://developers.cloudflare.com/fundamentals/api/get-started/keys/) environment variables to be set.

`list`/`enable`/`disable` the SSO email domains configured.

#### Why is this useful

Cloudflare allow Enterprise plans to configure IdP's to [enforce SSO access to the dashboard](https://developers.cloudflare.com/cloudflare-one/applications/configure-apps/dash-sso-apps/) across email domain(s).

:warning: If the IdP were to suffer an outage, access to the Cloudflare dashboard would be impacted as the SSO flow would fail.

In this instance, **disabling** the associated SSO email domain(s) will allow users to fallback to logging in via username/password/2FA.

#### Usage

```sh
$ cflr sso --help
$ cflr sso list :account_id
$ cflr sso disable :account_id  # an interactive pick list is returned
$ cflr sso enable :account_id   # an interactive pick list is returned
```

### `$ tokens`

- API endpoints: `/accounts/:account_id/tokens` (documented)
  - Requires [Global API Key](https://developers.cloudflare.com/fundamentals/api/get-started/keys/) environment variables to be set.
  - Requires "Account API Tokens Read" and "Account API Tokens Write" permissions.

`list`/`delete` Account-level API tokens. Delete supports interactive multi-select for bulk operations.

#### Why is this useful

Manage account-level API tokens programmatically. Useful for:
- **Token auditing**: List all tokens with their status, validity periods, and usage information
- **Token cleanup**: Safely delete multiple expired or unused tokens in bulk
- **Security management**: Quick removal of compromised or unnecessary tokens

#### Usage

```sh
$ cflr tokens --help

# List all tokens for an account
$ cflr tokens list :account_id

# Delete tokens interactively (shows multi-select checkbox interface)
$ cflr tokens delete :account_id

# Delete a specific token directly
$ cflr tokens delete :account_id --token-id :token_id

# View raw API response for debugging
$ cflr tokens list :account_id --debug
```

#### Interactive Multi-Select Deletion

When running `cflr tokens delete :account_id` without specifying `--token-id`, you'll see a checkbox interface:

- Use **Space** to select/deselect tokens
- Use **Enter** to confirm your selection
- Select multiple tokens for efficient bulk deletion
- Each token is processed individually with detailed success/failure reporting

## Environment Variables

Set these environment variables before using the CLI:

```sh
export CLOUDFLARE_EMAIL="your-email@example.com"
export CLOUDFLARE_API_KEY="your-global-api-key"
```

For secure management of these credentials, consider using [cf-vault](https://github.com/jacobbednarz/cf-vault).

## Development

This project uses:
- **uv** for Python package management
- **pytest** for testing (32+ tests)
- **ruff** for linting
- **black** for code formatting
- **typer** for CLI framework
- **rich** for beautiful terminal output

Use the provided `justfile` for common development tasks:

```sh
# Run all quality checks (lint, format, test)
just check

# Run tests only
just test

# Format code
just format

# Install in development mode
just install
```
