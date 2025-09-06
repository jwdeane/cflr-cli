import os
import sys
from typing import Optional

import httpx
import questionary
import typer
from rich import print
from rich.console import Console
from rich.table import Table

help = """
[bold]Manage Account-level API Tokens[/bold]

:key: [bold]API Token[/bold] authentication required for the [u]/accounts/:account_id/tokens[/u] endpoint.
Requires "Account API Tokens Read" and "Account API Tokens Write" permissions.
https://developers.cloudflare.com/api/resources/accounts/subresources/tokens/
"""
app = typer.Typer(
    add_completion=False, help=help, no_args_is_help=True, rich_markup_mode="rich"
)

API_BASE_URL = "https://api.cloudflare.com/client/v4"


def _validate_env_vars():
    """Validate required environment variables"""
    cloudflare_email = os.environ.get("CLOUDFLARE_EMAIL")
    cloudflare_api_key = os.environ.get("CLOUDFLARE_API_KEY")

    if not cloudflare_email:
        print("Missing [bold red]CLOUDFLARE_EMAIL[/bold red] environment variable.")
        sys.exit(1)

    if not cloudflare_api_key:
        print("Missing [bold red]CLOUDFLARE_API_KEY[/bold red] environment variable.")
        sys.exit(1)

    return cloudflare_email, cloudflare_api_key


def _get_auth_headers():
    """Get authentication headers with validated environment variables"""
    email, api_key = _validate_env_vars()
    return {"x-auth-email": email, "x-auth-key": api_key}


def _get_account_tokens(account_id: str):
    """Get all tokens for the account"""
    auth_headers = _get_auth_headers()
    r = httpx.get(
        f"{API_BASE_URL}/accounts/{account_id}/tokens", headers=auth_headers
    ).raise_for_status()
    data = r.json()

    if not data["success"]:
        error = data["errors"][0]["message"]
        print(f"API error: [red]{error}[/red]")
        raise typer.Exit(1)

    return data["result"]


@app.command(name="list")
def list_tokens(account_id: str, debug: bool = False):
    """
    List all Account-level API tokens
    """
    data = _get_account_tokens(account_id)

    if debug:
        from rich import print_json

        print_json(data=data)
        raise typer.Exit(0)

    if not data:
        print("No tokens found for this account.")
        return

    table = Table()
    table.add_column("Token ID", style="cyan", no_wrap=True)
    table.add_column("Name", style="magenta")
    table.add_column("Status", style="green")
    table.add_column("Valid From", style="yellow")
    table.add_column("Expires On", style="blue")

    for token in data:
        # Format dates if they exist - using correct API field names
        not_before = token.get("not_before", "Unknown")
        if not_before and not_before != "Unknown":
            not_before = not_before[:10]  # Show just the date part

        expires_on = token.get("expires_on", "Never")
        if expires_on and expires_on != "Never":
            expires_on = expires_on[:10]  # Show just the date part

        table.add_row(
            token.get("id", "N/A"),
            token.get("name", "Unnamed"),
            token.get("status", "Unknown"),
            not_before,
            expires_on,
        )

    console = Console()
    console.print(table)


@app.command(name="delete")
def delete_token(
    account_id: str,
    token_id: Optional[str] = typer.Option(
        None, "--token-id", "-t", help="Token ID to delete"
    ),
    debug: bool = False,
):
    """
    Delete an Account-level API token
    """
    # If no token_id provided, show list and let user select
    if not token_id:
        tokens = _get_account_tokens(account_id)

        if not tokens:
            print("No tokens found for this account.")
            raise typer.Exit(1)

        # Create choices for interactive selection
        choices = []
        token_map = {}
        for token in tokens:
            name = token.get("name", "Unnamed")
            token_id_val = token.get("id", "N/A")
            status = token.get("status", "Unknown")
            choice_text = f"{name} ({token_id_val[:8]}...) - {status}"
            choices.append(choice_text)
            token_map[choice_text] = token_id_val

        if not choices:
            print("No tokens available to delete.")
            raise typer.Exit(1)

        selected = questionary.select(
            message="Which token would you like to delete?", choices=choices
        ).ask()

        if not selected:
            print("No token selected.")
            raise typer.Exit(1)

        token_id = token_map[selected]

    # Confirm deletion
    confirm = questionary.confirm(
        f"Are you sure you want to delete token {token_id}? This action cannot be undone."
    ).ask()

    if not confirm:
        print("Deletion cancelled.")
        raise typer.Exit(0)

    # Delete the token
    auth_headers = _get_auth_headers()
    r = httpx.delete(
        f"{API_BASE_URL}/accounts/{account_id}/tokens/{token_id}",
        headers=auth_headers,
    ).raise_for_status()
    data = r.json()

    if debug:
        from rich import print_json

        print_json(data=data)
        raise typer.Exit(1)

    if not data.get("success", False):
        error = data.get("errors", [{"message": "Unknown error"}])[0]["message"]
        print(f"API error: [red]{error}[/red]")
        raise typer.Exit(1)

    print(
        f":sparkles: Success! Token [bold red]deleted[/bold red]: [bold]{token_id}[/bold]"
    )


if __name__ == "__main__":
    app()
