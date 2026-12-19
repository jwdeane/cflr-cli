# `cflr` a Cloudflare Admin CLI

A collection of commands for working with a Cloudflare account.

## Features

- **SSO Management**: Toggle SSO email domains for Enterprise accounts
- **Account Token Management**: List and delete account-level API tokens with multi-select support
- **User Token Management**: List and delete user-scoped API tokens with multi-select support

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

`list`/`delete`/`info` Account-level API tokens. Delete supports interactive multi-select for bulk operations, info displays detailed token information including scopes.

#### Why is this useful

Manage account-level API tokens programmatically. Useful for:
- **Token auditing**: List all tokens with their status, validity periods, and usage information
- **Token cleanup**: Safely delete multiple expired or unused tokens in bulk
- **Security management**: Quick removal of compromised or unnecessary tokens
- **Scope analysis**: View detailed token permissions, policies, and IP restrictions

#### Usage

```sh
$ cflr tokens --help

# List all tokens for an account
$ cflr tokens list :account_id

# Delete tokens interactively (shows multi-select checkbox interface)
$ cflr tokens delete :account_id

# Delete a specific token directly
$ cflr tokens delete :account_id --token-id :token_id

# View detailed token information (interactive selection)
$ cflr tokens info :account_id

# View specific token information directly
$ cflr tokens info :account_id --token-id :token_id

# View raw API response for debugging
$ cflr tokens list :account_id --debug
$ cflr tokens info :account_id --token-id :token_id --debug
```

#### Interactive Multi-Select Deletion

When running `cflr tokens delete :account_id` without specifying `--token-id`, you'll see a checkbox interface:

- Use **Space** to select/deselect tokens
- Use **Enter** to confirm your selection
- Select multiple tokens for efficient bulk deletion
- Each token is processed individually with detailed success/failure reporting

#### Token Information Display

The `info` command provides comprehensive token details in a beautifully formatted display:

- **Basic Information**: Token ID, name, status, validity period
- **IP Restrictions**: Allowed and blocked IP addresses/CIDRs (if configured)
- **Scope Analysis**: Detailed permission groups and resource access
- **Policy Trees**: Visual representation of token policies with effects (allow/deny)

The interactive mode shows a selection list when no `--token-id` is specified, making it easy to explore token details without remembering token IDs.

### `$ user-tokens`

- API endpoints: `/user/tokens` (documented)
  - Requires [Global API Key](https://developers.cloudflare.com/fundamentals/api/get-started/keys/) environment variables to be set.
  - Requires "API Tokens Read" and "API Tokens Write" permissions.

`list`/`delete`/`info` User-scoped API tokens. Delete supports interactive multi-select for bulk operations, info displays detailed token information including scopes.

#### Why is this useful

Manage user-scoped API tokens programmatically. Useful for:
- **Personal token auditing**: List all your user-scoped tokens with their status and validity periods
- **Personal token cleanup**: Safely delete multiple expired or unused personal tokens in bulk
- **Personal security management**: Quick removal of compromised or unnecessary personal tokens
- **Personal scope analysis**: View detailed token permissions, policies, and IP restrictions for your user tokens

#### Usage

```sh
$ cflr user-tokens --help

# List all user-scoped tokens
$ cflr user-tokens list

# Delete user tokens interactively (shows multi-select checkbox interface)
$ cflr user-tokens delete

# Delete a specific user token directly
$ cflr user-tokens delete --token-id :token_id

# View detailed user token information (interactive selection)
$ cflr user-tokens info

# View specific user token information directly
$ cflr user-tokens info --token-id :token_id

# View raw API response for debugging
$ cflr user-tokens list --debug
$ cflr user-tokens info --token-id :token_id --debug
```

#### Interactive Multi-Select Deletion

When running `cflr user-tokens delete` without specifying `--token-id`, you'll see a checkbox interface:

- Use **Space** to select/deselect tokens
- Use **Enter** to confirm your selection
- Select multiple tokens for efficient bulk deletion
- Each token is processed individually with detailed success/failure reporting

#### User Token Information Display

The `info` command provides comprehensive user token details in a beautifully formatted display:

- **Basic Information**: Token ID, name, status, validity period
- **IP Restrictions**: Allowed and blocked IP addresses/CIDRs (if configured)
- **Scope Analysis**: Detailed permission groups and resource access
- **Policy Trees**: Visual representation of token policies with effects (allow/deny)

The interactive mode shows a selection list when no `--token-id` is specified, making it easy to explore token details without remembering token IDs.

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
- **pytest** for testing (39+ tests)
- **ruff** for linting
- **black** for code formatting
- **typer** for CLI framework
- **rich** for beautiful terminal output with panels, trees, and tables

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
