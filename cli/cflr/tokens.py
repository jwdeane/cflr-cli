import os

import httpx
import questionary
import typer
from rich import print, print_json
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from datetime import datetime

help = """
[bold]Manage account-level API tokens[/bold]

List and delete account-level tokens for a given account.
"""

app = typer.Typer(
    add_completion=False, help=help, no_args_is_help=True, rich_markup_mode="rich"
)

API_BASE_URL = "https://api.cloudflare.com/client/v4"


def _auth_headers():
    email = os.environ.get("CLOUDFLARE_EMAIL")
    api_key = os.environ.get("CLOUDFLARE_API_KEY")

    missing = []
    if not email:
        missing.append("CLOUDFLARE_EMAIL")
    if not api_key:
        missing.append("CLOUDFLARE_API_KEY")

    if missing:
        for var in missing:
            print(f"Missing [bold red]{var}[/bold red] environment variable.")
        print("[red]Set required environment variables and try again[/red].")
        raise typer.Exit(1)

    return {"x-auth-email": email, "x-auth-key": api_key}


def _get_tokens(account_id: str):
    r = httpx.get(
        f"{API_BASE_URL}/accounts/{account_id}/tokens", headers=_auth_headers()
    ).raise_for_status()
    data = r.json()
    if not data.get("success"):
        error = data.get("errors", [{}])[0].get("message", "Unknown error")
        print(f"API error: [red]{error}[/red]")
        raise typer.Exit(1)
    return data["result"]


def _get_token(account_id: str, token_id: str):
    r = httpx.get(
        f"{API_BASE_URL}/accounts/{account_id}/tokens/{token_id}",
        headers=_auth_headers(),
    ).raise_for_status()
    data = r.json()
    if not data.get("success"):
        error = data.get("errors", [{}])[0].get("message", "Unknown error")
        print(f"API error: [red]{error}[/red]")
        raise typer.Exit(1)
    return data["result"]


@app.command(name="list")
def list_tokens(
    account_id: str,
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON"),
    debug: bool = False,
):
    """
    List account-level tokens for the account
    """
    data = _get_tokens(account_id)

    if json_out or debug:
        print_json(data=data)
        raise typer.Exit(0)

    table = Table()
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="magenta")
    table.add_column("Status", style="green")
    table.add_column("Created", style="yellow")
    table.add_column("Last Used", style="yellow")

    def _fmt_ts(value):
        if not value:
            return "-"
        try:
            # Cloudflare uses RFC3339/ISO8601 with Z
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M")
        except Exception:
            return str(value)

    for token in data:
        table.add_row(
            str(token.get("id", "")),
            str(token.get("name", "")),
            str(token.get("status", "")),
            _fmt_ts(token.get("created_on") or token.get("created")),
            _fmt_ts(token.get("last_used_on") or token.get("last_used")),
        )

    Console().print(table)


@app.command(name="delete")
def delete_token(
    account_id: str,
    token_ids: list[str] = typer.Argument(None),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation"),
    debug: bool = False,
):
    """
    Delete one or more account-level tokens by ID. If no IDs are provided,
    an interactive multi-select will be shown.
    """
    # allow interactive multi-select if no IDs provided
    if not token_ids:
        tokens = _get_tokens(account_id)
        if not tokens:
            print("No tokens found. Exiting.")
            raise typer.Exit(1)
        choices = [f"{t.get('name','')} ({t.get('id','')})" for t in tokens]
        selected = (
            questionary.checkbox(
                message="Select token(s) to delete", choices=choices
            ).ask()
            or []
        )
        if not selected:
            print("No selection made. Aborting.")
            raise typer.Exit(1)
        # extract id from '(id)' suffix
        token_ids = [c.split("(")[-1].rstrip(")") for c in selected]

    # confirmation
    if not yes:
        summary = ", ".join(token_ids)
        prompt = (
            f"Delete token {summary}?"
            if len(token_ids) == 1
            else f"Delete {len(token_ids)} tokens ({summary})?"
        )
        confirmed = questionary.confirm(prompt).ask()
        if not confirmed:
            print("Aborted.")
            raise typer.Exit(1)

    failures: list[tuple[str, str]] = []
    for tid in token_ids:
        r = httpx.delete(
            f"{API_BASE_URL}/accounts/{account_id}/tokens/{tid}",
            headers=_auth_headers(),
        ).raise_for_status()
        data = r.json()

        if debug:
            print_json(data=data)

        if not data.get("success"):
            error = data.get("errors", [{}])[0].get("message", "Unknown error")
            failures.append((tid, error))
        else:
            print(f":sparkles: Success, token [bold]{tid}[/bold] deleted")

    if failures:
        for tid, err in failures:
            print(f"API error deleting [bold]{tid}[/bold]: [red]{err}[/red]")
        raise typer.Exit(1)


@app.command(name="info")
def token_info(
    account_id: str,
    token_id: str | None = typer.Argument(None),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON"),
    debug: bool = False,
):
    """
    Show details for a token, including scopes. If no token ID is provided,
    an interactive selector is shown.
    """
    # Interactive select if token_id is not provided
    if token_id is None:
        tokens = _get_tokens(account_id)
        if not tokens:
            print("No tokens found. Exiting.")
            raise typer.Exit(1)
        choices = [f"{t.get('name','')} ({t.get('id','')})" for t in tokens]
        choice = questionary.select(
            message="Select a token to inspect", choices=choices
        ).ask()
        token_id = choice.split("(")[-1].rstrip(")")

    data = _get_token(account_id, token_id)

    if json_out or debug:
        print_json(data=data)
        raise typer.Exit(0)

    # Summary panel styled like the screenshot
    table = Table.grid(padding=(0, 2))
    table.add_column(style="cyan")
    table.add_column(style="magenta")

    def _fmt_ts(value):
        if not value:
            return "-"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M")
        except Exception:
            return str(value)

    table.add_row("Token ID", str(data.get("id", "")))
    table.add_row("Name", str(data.get("name", "")))
    table.add_row("Status", str(data.get("status", "")))
    valid_from = _fmt_ts(
        data.get("valid_from") or data.get("created_on") or data.get("created")
    )
    expires_on = _fmt_ts(data.get("expires_on") or data.get("expires") or None)
    table.add_row("Valid From", valid_from)
    table.add_row("Expires On", expires_on)

    console = Console()
    console.print(Panel.fit(table, title="Token Information"))

    # Scopes / policies tree
    console.print()
    console.print("[bold]Token Scopes & Permissions:[/bold]")

    policies = data.get("policies")
    scopes = data.get("scopes") if policies is None else None

    if policies is not None:
        root = Tree("")
        for i, pol in enumerate(policies, start=1):
            node = root.add(f"Policy {i}")
            effect = pol.get("effect") or pol.get("action") or "-"
            node.add(f"[cyan]Effect:[/cyan] {effect}")
            pg = pol.get("permission_groups") or pol.get("permissionGroups") or []
            if pg:
                pg_node = node.add("[cyan]Permission Groups:[/cyan]")
                for g in pg:
                    name = g.get("name") or g.get("display_name") or ""
                    ident = g.get("id") or g.get("identifier") or ""
                    if ident:
                        pg_node.add(f"{name} ({ident})")
                    else:
                        pg_node.add(str(name))
            resources = pol.get("resources") or []
            if resources:
                res_node = node.add("[cyan]Resources:[/cyan]")
                for r in resources:
                    res_node.add(str(r))
        console.print(root)
    elif scopes is not None:
        # Flat scopes list as fallback
        table2 = Table()
        table2.add_column("Permission", style="green")
        table2.add_column("Resource", style="yellow")

        def _row_from_scope(item):
            if isinstance(item, dict):
                perm = item.get("permission") or item.get("scope") or ""
                res = item.get("resource") or item.get("resources") or ""
                if isinstance(res, (list, tuple)):
                    res = ", ".join(map(str, res))
                return str(perm), str(res)
            return str(item), ""

        any_rows = False
        for sc in scopes:
            perm, res = _row_from_scope(sc)
            table2.add_row(perm, res)
            any_rows = True
        if any_rows:
            console.print(table2)
        else:
            print("No scopes found.")
    else:
        print("No scopes found.")
