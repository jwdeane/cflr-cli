from typer.testing import CliRunner

from cflr.cli import app


def test_top_level_help_without_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)

    runner = CliRunner()
    result = runner.invoke(app, ["--help"])  # should not require env

    assert result.exit_code == 0
    assert "Usage:" in result.output
    assert "sso" in result.output


def test_sso_group_help_without_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "--help"])  # should not require env

    assert result.exit_code == 0
    assert "Toggle configured SSO email domain" in result.output
