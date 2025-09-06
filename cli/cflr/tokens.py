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


def _get_token_info(account_id: str, token_id: str):
    """Get detailed information for a specific token"""
    auth_headers = _get_auth_headers()
    r = httpx.get(
        f"{API_BASE_URL}/accounts/{account_id}/tokens/{token_id}", headers=auth_headers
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
    Delete Account-level API token(s). Supports interactive multi-select when no token ID is provided.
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

        selected = questionary.checkbox(
            message="Which tokens would you like to delete? (Use space to select/deselect, enter to confirm)",
            choices=choices,
        ).ask()

        if not selected:
            print("No tokens selected.")
            raise typer.Exit(1)

        # Get token IDs for selected tokens
        selected_token_ids = [token_map[choice] for choice in selected]
    else:
        # Single token provided via --token-id
        selected_token_ids = [token_id]

    # Confirm deletion
    if len(selected_token_ids) == 1:
        confirm_message = f"Are you sure you want to delete token {selected_token_ids[0]}? This action cannot be undone."
    else:
        confirm_message = f"Are you sure you want to delete {len(selected_token_ids)} tokens? This action cannot be undone."

    confirm = questionary.confirm(confirm_message).ask()

    if not confirm:
        print("Deletion cancelled.")
        raise typer.Exit(0)

    # Delete the tokens
    auth_headers = _get_auth_headers()
    deleted_tokens = []
    failed_tokens = []

    for token_id in selected_token_ids:
        try:
            r = httpx.delete(
                f"{API_BASE_URL}/accounts/{account_id}/tokens/{token_id}",
                headers=auth_headers,
            ).raise_for_status()
            data = r.json()

            if debug:
                from rich import print_json

                print_json(data=data)

            if data.get("success", False):
                deleted_tokens.append(token_id)
            else:
                error = data.get("errors", [{"message": "Unknown error"}])[0]["message"]
                failed_tokens.append(f"{token_id}: {error}")
        except Exception as e:
            failed_tokens.append(f"{token_id}: {str(e)}")

    # Report results
    if deleted_tokens:
        if len(deleted_tokens) == 1:
            print(
                f":sparkles: Success! Token [bold red]deleted[/bold red]: [bold]{deleted_tokens[0]}[/bold]"
            )
        else:
            print(
                f":sparkles: Success! [bold red]Deleted[/bold red] {len(deleted_tokens)} tokens:"
            )
            for token_id in deleted_tokens:
                print(f"  • {token_id}")

    if failed_tokens:
        print(f"\n[red]Failed to delete {len(failed_tokens)} token(s):[/red]")
        for failure in failed_tokens:
            print(f"  • {failure}")

    if failed_tokens and not deleted_tokens:
        raise typer.Exit(1)


@app.command(name="info")
def token_info(
    account_id: str,
    token_id: Optional[str] = typer.Option(
        None, "--token-id", "-t", help="Token ID to query"
    ),
    debug: bool = False,
):
    """
    Display detailed information about a specific Account-level API token including scopes and policies.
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
            print("No tokens available to query.")
            raise typer.Exit(1)

        selected = questionary.select(
            message="Which token would you like to view details for?", choices=choices
        ).ask()

        if not selected:
            print("No token selected.")
            raise typer.Exit(1)

        token_id = token_map[selected]

    # Get detailed token information
    token_data = _get_token_info(account_id, token_id)

    if debug:
        from rich import print_json

        print_json(data=token_data)
        raise typer.Exit(0)

    # Display token information in a formatted way
    from rich.panel import Panel
    from rich.tree import Tree

    console = Console()

    # Basic token information
    basic_info = Table(show_header=False, box=None, padding=(0, 2))
    basic_info.add_column("Field", style="bold cyan", no_wrap=True)
    basic_info.add_column("Value", style="white")

    basic_info.add_row("Token ID", token_data.get("id", "N/A"))
    basic_info.add_row("Name", token_data.get("name", "Unnamed"))
    basic_info.add_row("Status", token_data.get("status", "Unknown"))

    # Format dates
    not_before = token_data.get("not_before", "Unknown")
    if not_before and not_before != "Unknown":
        not_before = not_before[:19].replace("T", " ")  # Show date and time
    basic_info.add_row("Valid From", not_before)

    expires_on = token_data.get("expires_on", "Never")
    if expires_on and expires_on != "Never":
        expires_on = expires_on[:19].replace("T", " ")  # Show date and time
    basic_info.add_row("Expires On", expires_on)

    console.print(
        Panel(basic_info, title="[bold]Token Information[/bold]", border_style="blue")
    )

    # Display IP conditions if present
    condition = token_data.get("condition", {})
    if condition:
        ip_condition = condition.get("request_ip", {})
        if ip_condition:
            ip_info = Table(show_header=False, box=None, padding=(0, 2))
            ip_info.add_column("Type", style="bold yellow", no_wrap=True)
            ip_info.add_column("IPs/CIDRs", style="white")

            allowed_ips = ip_condition.get("in", [])
            blocked_ips = ip_condition.get("not_in", [])

            if allowed_ips:
                ip_info.add_row("Allowed", ", ".join(allowed_ips))
            if blocked_ips:
                ip_info.add_row("Blocked", ", ".join(blocked_ips))

            if allowed_ips or blocked_ips:
                console.print(
                    Panel(
                        ip_info,
                        title="[bold]IP Restrictions[/bold]",
                        border_style="yellow",
                    )
                )

    # Display policies and scopes
    policies = token_data.get("policies", [])
    if policies:
        console.print("\n[bold]Token Scopes & Permissions:[/bold]")

        for i, policy in enumerate(policies, 1):
            policy_tree = Tree(f"[bold cyan]Policy {i}[/bold cyan]")

            # Effect (allow/deny)
            effect = policy.get("effect", "unknown")
            effect_style = "green" if effect == "allow" else "red"
            policy_tree.add(
                f"[bold {effect_style}]Effect:[/bold {effect_style}] {effect}"
            )

            # Permission groups (scopes)
            perm_groups = policy.get("permission_groups", [])
            if perm_groups:
                perms_node = policy_tree.add(
                    "[bold yellow]Permission Groups:[/bold yellow]"
                )
                for perm_group in perm_groups:
                    group_id = perm_group.get("id", "unknown")
                    group_name = perm_group.get("name", group_id)
                    perms_node.add(f"[magenta]{group_name}[/magenta] ({group_id})")

            # Resources
            resources = policy.get("resources", {})
            if resources:
                resources_node = policy_tree.add("[bold green]Resources:[/bold green]")
                for resource_type, resource_ids in resources.items():
                    if resource_ids:
                        if resource_ids == ["*"]:
                            resources_node.add(f"[cyan]{resource_type}:[/cyan] All (*)")
                        else:
                            resources_node.add(
                                f"[cyan]{resource_type}:[/cyan] {', '.join(resource_ids[:3])}{'...' if len(resource_ids) > 3 else ''}"
                            )

            console.print(policy_tree)
    else:
        console.print("\n[yellow]No policies/scopes found for this token.[/yellow]")


if __name__ == "__main__":
    app()
