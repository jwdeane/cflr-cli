# `cflr` a Cloudflare Admin CLI

A collection of commands for working with a Cloudflare account.

This package authenticates against the [Cloudflare API](https://developers.cloudflare.com/api/) using environment variables. For managing these securely consider the excellent [cf-vault](https://github.com/jacobbednarz/cf-vault) project.

## Quickstart

:warning: Python `>=3.11.x` required.

We use `uv` for environment and dependency management.

```sh
# create & activate a local venv managed by uv
uv venv
source .venv/bin/activate

# install project + dev tools (ruff, black, pytest)
uv sync --group dev

# run the CLI
uv run cflr --help
# or
uv run python -m cflr --help
# or directly
uv run python cflr/cli.py --help

# common tasks
uv run ruff check cli
uv run black cli
uv run pytest -q
```

## UV cache in sandbox/CI

Some sandboxes/CI restrict writing to `~/.cache`. Use a local cache to keep uv writes inside the repo.

From repo root:

```sh
export UV_CACHE_DIR=cli/.uv-cache
cd cli
uv sync --group dev
uv run pytest -q
```

Or if already inside `cli/`:

```sh
export UV_CACHE_DIR=.uv-cache
uv sync --group dev
uv run pytest -q
```

GitHub Actions example:

```yaml
name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - uses: astral-sh/setup-uv@v4
      - name: Lint and test
        working-directory: cli
        env:
          UV_CACHE_DIR: .uv-cache
        run: |
          uv sync --group dev
          uv run ruff check cli
          uv run pytest -q
```

## Dependency groups vs extras

This project uses uv `[dependency-groups]` for development tools (ruff, black, pytest). Install them with:

```sh
uv sync --group dev
```

We do not publish a `.[dev]` pip extra; consumers should install only the base package. Use groups for local development and CI.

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
$ cflr sso list :account_id --json   # raw JSON output
$ cflr sso disable :account_id  # an interactive pick list is returned
$ cflr sso enable :account_id   # an interactive pick list is returned
```

### `$ tokens`

Manage account-level tokens for an account. Requires Global API Key auth (same env vars as above).

```sh
$ cflr tokens --help
$ cflr tokens list :account_id
$ cflr tokens list :account_id --json                 # raw JSON output
$ cflr tokens delete :account_id :token_id            # delete by ID (non-interactive)
$ cflr tokens delete :account_id :id1 :id2 -y         # delete multiple by IDs (skips confirm)
$ cflr tokens delete :account_id                      # interactive multi-select + confirm
$ cflr tokens info :account_id :token_id              # show details & scopes for a token
$ cflr tokens info :account_id :token_id --json       # raw JSON output
$ cflr tokens info :account_id                        # interactive select, then show details
```

Notes:
- The list view includes Created and Last Used columns (UTC, YYYY-MM-DD HH:MM).
- The info view renders token metadata and a table of scopes (permission/resource).

### `$ user-tokens`

Manage user-scoped tokens for the authenticated user.

```sh
$ cflr user-tokens --help
$ cflr user-tokens list
$ cflr user-tokens list --json                  # raw JSON output
$ cflr user-tokens info :token_id               # show details & scopes for a user token
$ cflr user-tokens delete :token_id -y          # delete by ID (non-interactive)
$ cflr user-tokens delete                       # interactive multi-select + confirm
```
