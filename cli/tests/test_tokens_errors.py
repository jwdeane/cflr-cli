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


def test_tokens_list_api_error(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_api_error("list failed"))

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "list", "acc_123"])  # error path

    assert result.exit_code != 0
    assert "API error" in result.output
    assert "list failed" in result.output


def test_tokens_delete_api_error(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_delete(url, headers):  # noqa: ARG001
        return FakeResponse(_api_error("delete failed"))

    monkeypatch.setattr("cflr.tokens.httpx.delete", fake_delete)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "delete", "acc_123", "tok", "-y"]
    )  # error path

    assert result.exit_code != 0
    assert "API error" in result.output
    assert "delete failed" in result.output
