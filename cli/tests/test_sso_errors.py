from typer.testing import CliRunner

from cflr.cli import app


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return self

    def json(self):
        return self._payload


def _api_error(message="boom"):
    return {"success": False, "errors": [{"message": message}]}


def test_list_handles_api_error(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_api_error("list failed"))

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "list", "acc_123"])  # error path

    assert result.exit_code != 0
    assert "API error" in result.output
    assert "list failed" in result.output


def test_enable_handles_api_error(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_api_error("enable failed"))

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "enable", "acc_123"])  # error path

    assert result.exit_code != 0
    assert "API error" in result.output
    assert "enable failed" in result.output


def test_disable_handles_api_error(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_api_error("disable failed"))

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "disable", "acc_123"])  # error path

    assert result.exit_code != 0
    assert "API error" in result.output
    assert "disable failed" in result.output

