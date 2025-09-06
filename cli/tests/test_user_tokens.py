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
    return {"success": True, "result": result if result is not None else []}


def test_user_tokens_help_without_env(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_EMAIL", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_KEY", raising=False)
    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "--help"])  # should render
    assert result.exit_code == 0
    assert "Manage user-scoped API tokens" in result.output


def test_user_tokens_list_json(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(
            _ok([{"id": "u1", "name": "local-dev", "status": "active"}])
        )

    monkeypatch.setattr("cflr.user_tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "list", "--json"])  # json output
    assert result.exit_code == 0
    assert '"id": "u1"' in result.output


def test_user_tokens_info_by_id(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        if url.endswith("/user/tokens/u1"):
            return FakeResponse(
                {
                    "success": True,
                    "result": {
                        "id": "u1",
                        "name": "local-dev",
                        "status": "active",
                        "scopes": [
                            {"permission": "user.settings.read", "resource": "*"}
                        ],
                    },
                }
            )
        raise AssertionError("Unexpected URL")

    monkeypatch.setattr("cflr.user_tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "info", "u1"])  # summary + scopes
    assert result.exit_code == 0
    assert "local-dev" in result.output
    assert "user.settings.read" in result.output


def test_user_tokens_delete_by_id(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    deletes = []

    def fake_delete(url, headers):  # noqa: ARG001
        deletes.append(url)
        return FakeResponse({"success": True, "result": {}})

    monkeypatch.setattr("cflr.user_tokens.httpx.delete", fake_delete)

    runner = CliRunner()
    result = runner.invoke(
        app, ["user-tokens", "delete", "u1", "-y"]
    )  # non-interactive
    assert result.exit_code == 0
    assert any(u.endswith("/user/tokens/u1") for u in deletes)
