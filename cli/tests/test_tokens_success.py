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


def test_tokens_list_success(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    tokens = [
        {
            "id": "t1",
            "name": "build-bot",
            "status": "active",
            "created_on": "2024-01-01T00:00:00Z",
            "last_used_on": "2024-01-05T12:30:45Z",
        },
        {
            "id": "t2",
            "name": "audit",
            "status": "revoked",
            "created_on": "2023-12-31T23:59:59Z",
            "last_used_on": None,
        },
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_ok(tokens))

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "list", "acc_123"])  # non-interactive

    assert result.exit_code == 0
    assert "build-bot" in result.output
    assert "audit" in result.output
    # created/last used columns present
    assert "2024-01-01" in result.output
    assert "2024-01-05" in result.output


def test_tokens_list_json(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    tokens = [
        {"id": "t1", "name": "build-bot", "status": "active"},
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_ok(tokens))

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["tokens", "list", "acc_123", "--json"])  # json output

    assert result.exit_code == 0
    assert '"id": "t1"' in result.output


def test_tokens_delete_success_by_id(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_delete(url, headers):  # noqa: ARG001
        return FakeResponse({"success": True, "result": {}})

    monkeypatch.setattr("cflr.tokens.httpx.delete", fake_delete)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "delete", "acc_123", "t1", "-y"]
    )  # non-interactive

    assert result.exit_code == 0
    assert "deleted" in result.output.lower()


def test_tokens_delete_success_interactive(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    data = [
        {"id": "t1", "name": "build-bot", "status": "active"},
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_ok(data))

    def fake_delete(url, headers):  # noqa: ARG001
        return FakeResponse({"success": True, "result": {}})

    class _Checkbox:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            return [self._choices[0]]

    captured = {"msg": None}

    class _Confirm:
        def __init__(self, message):
            captured["msg"] = message

        def ask(self):
            return True

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)
    monkeypatch.setattr("cflr.tokens.httpx.delete", fake_delete)
    monkeypatch.setattr("cflr.tokens.questionary.checkbox", _Checkbox)
    monkeypatch.setattr("cflr.tokens.questionary.confirm", _Confirm)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "delete", "acc_123"]
    )  # interactive path mocked

    assert result.exit_code == 0
    assert "deleted" in result.output.lower()
    assert captured["msg"] == "Delete token t1?"


def test_tokens_delete_success_interactive_multi(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    data = [
        {"id": "t1", "name": "build-bot", "status": "active"},
        {"id": "t2", "name": "audit", "status": "active"},
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_ok(data))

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

    monkeypatch.setattr("cflr.tokens.httpx.get", fake_get)
    monkeypatch.setattr("cflr.tokens.httpx.delete", fake_delete)
    monkeypatch.setattr("cflr.tokens.questionary.checkbox", _Checkbox)
    monkeypatch.setattr("cflr.tokens.questionary.confirm", _Confirm)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "delete", "acc_123"]
    )  # interactive multi-select

    assert result.exit_code == 0
    assert "deleted" in result.output.lower()
    assert any(u.endswith("/tokens/t1") for u in deletes)
    assert any(u.endswith("/tokens/t2") for u in deletes)
    assert captured["msg"].startswith("Delete 2 tokens (")


def test_tokens_delete_multiple_by_ids(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    deletes: list[str] = []

    def fake_delete(url, headers):  # noqa: ARG001
        deletes.append(url)
        return FakeResponse({"success": True, "result": {}})

    monkeypatch.setattr("cflr.tokens.httpx.delete", fake_delete)

    runner = CliRunner()
    result = runner.invoke(
        app, ["tokens", "delete", "acc_123", "t1", "t2", "-y"]
    )  # by ids

    assert result.exit_code == 0
    assert any(u.endswith("/tokens/t1") for u in deletes)
    assert any(u.endswith("/tokens/t2") for u in deletes)
