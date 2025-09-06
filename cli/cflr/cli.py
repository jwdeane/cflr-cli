import typer

from cflr import sso, tokens, user_tokens

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode="rich",
)
app.add_typer(sso.app, name="sso", short_help="Toggle configured SSO email domains")
app.add_typer(tokens.app, name="tokens", short_help="Manage account-level tokens")
app.add_typer(
    user_tokens.app,
    name="user-tokens",
    short_help="Manage user-scoped tokens",
)

if __name__ == "__main__":
    app()
