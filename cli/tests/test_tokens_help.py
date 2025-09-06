from typer.testing import CliRunner

from cflr.cli import app


def test_tokens_help_without_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "--help"])  # should not require env

    assert result.exit_code == 0
    assert "Manage account-level API tokens" in result.output
