from typer.testing import CliRunner

from cflr.cli import app


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return self

    def json(self):
        return self._payload


def _ok(result=None):
    return {"success": True, "result": result}


def test_token_info_help_without_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "info", "--help"])  # should not require env

    assert result.exit_code == 0
    assert "Show details for a token" in result.output


def test_token_info_by_id(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    token = {
        "id": "t1",
        "name": "build-bot",
        "status": "active",
        "created_on": "2024-01-01T00:00:00Z",
        "last_used_on": "2024-01-05T12:30:45Z",
        "scopes": [
            {"permission": "account.settings.read", "resource": "*"},
            {"permission": "zone.dns.write", "resource": "zone:example.com"},
        ],
    }

    def fake_get(url, headers):  # noqa: ARG001
        assert url.endswith("/tokens/t1")
        return FakeResponse(_ok(token))

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "info", "acc", "t1"])  # non-interactive

    assert result.exit_code == 0
    assert "build-bot" in result.output
    assert "account.settings.read" in result.output
    assert "zone.dns.write" in result.output


def test_token_info_json(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    token = {
        "id": "t1",
        "name": "build-bot",
        "status": "active",
        "scopes": [],
    }

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_ok(token))

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "info", "acc", "t1", "--json"]
    )  # json output

    assert result.exit_code == 0
    assert '"id": "t1"' in result.output


def test_token_info_interactive(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    list_tokens = [
        {"id": "t1", "name": "build-bot"},
        {"id": "t2", "name": "audit"},
    ]
    token = {
        "id": "t2",
        "name": "audit",
        "status": "active",
        "created_on": "2024-02-01T00:00:00Z",
        "last_used_on": None,
        "scopes": [
            {"permission": "account.storage.read", "resource": "*"},
        ],
    }

    def fake_get(url, headers):  # noqa: ARG001
        if url.endswith("/tokens"):
            return FakeResponse(_ok(list_tokens))
        if url.endswith("/tokens/t2"):
            return FakeResponse(_ok(token))
        raise AssertionError("Unexpected URL: " + url)

    class _Select:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            # pick second token by returning its label
            return self._choices[1]

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)
    monkeypatch.setattr("cflr.tokens.questionary.select", _Select)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "info", "acc"])  # interactive select

    assert result.exit_code == 0
    assert "audit" in result.output
    assert "account.storage.read" in result.output
