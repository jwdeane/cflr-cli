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


def test_user_tokens_info_interactive(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    # Return list, then details for selected token
    def fake_get(url, headers):  # noqa: ARG001
        if url.endswith("/user/tokens"):
            return FakeResponse(
                _ok(
                    [
                        {"id": "u1", "name": "local-dev"},
                        {"id": "u2", "name": "ci-bot"},
                    ]
                )
            )
        if url.endswith("/user/tokens/u2"):
            return FakeResponse(
                {
                    "success": True,
                    "result": {
                        "id": "u2",
                        "name": "ci-bot",
                        "status": "active",
                        "scopes": [{"permission": "user.tokens.read", "resource": "*"}],
                    },
                }
            )
        raise AssertionError("Unexpected URL: " + url)

    class _Select:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            return self._choices[1]  # pick second token

    monkeypatch.setattr("cflr.user_tokens.httpx.get", fake_get)
    monkeypatch.setattr("cflr.user_tokens.questionary.select", _Select)

    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "info"])  # interactive
    assert result.exit_code == 0
    assert "ci-bot" in result.output
    assert "user.tokens.read" in result.output


def test_user_tokens_delete_interactive_multi(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(
            _ok(
                [
                    {"id": "u1", "name": "local-dev"},
                    {"id": "u2", "name": "ci-bot"},
                ]
            )
        )

    deletes: list[str] = []

    def fake_delete(url, headers):  # noqa: ARG001
        deletes.append(url)
        return FakeResponse({"success": True, "result": {}})

    captured = {"msg": None}

    class _Checkbox:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            return self._choices  # select both

    class _Confirm:
        def __init__(self, message):
            captured["msg"] = message

        def ask(self):
            return True

    monkeypatch.setattr("cflr.user_tokens.httpx.get", fake_get)
    monkeypatch.setattr("cflr.user_tokens.httpx.delete", fake_delete)
    monkeypatch.setattr("cflr.user_tokens.questionary.checkbox", _Checkbox)
    monkeypatch.setattr("cflr.user_tokens.questionary.confirm", _Confirm)

    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "delete"])  # interactive multi
    assert result.exit_code == 0
    assert any(u.endswith("/user/tokens/u1") for u in deletes)
    assert any(u.endswith("/user/tokens/u2") for u in deletes)
    assert captured["msg"].startswith("Delete 2 tokens (")


def test_user_tokens_delete_multiple_by_ids(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    deletes: list[str] = []

    def fake_delete(url, headers):  # noqa: ARG001
        deletes.append(url)
        return FakeResponse({"success": True, "result": {}})

    monkeypatch.setattr("cflr.user_tokens.httpx.delete", fake_delete)

    runner = CliRunner()
    result = runner.invoke(app, ["user-tokens", "delete", "u1", "u2", "-y"])  # by ids
    assert result.exit_code == 0
    assert any(u.endswith("/user/tokens/u1") for u in deletes)
    assert any(u.endswith("/user/tokens/u2") for u in deletes)
