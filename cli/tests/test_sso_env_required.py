from typer.testing import CliRunner

from cflr.cli import app


def test_sso_list_requires_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "list", "acc_123"])

    assert result.exit_code != 0
    # Rich applies styling, but plain substrings should appear
    assert "Missing" in result.output
    assert "CLOUDFLARE_EMAIL" in result.output
    assert "CLOUDFLARE_API_KEY" in result.output
    assert "Set required environment variables" in result.output
