from typer.testing import CliRunner

from cflr.cli import app


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return self

    def json(self):
        return self._payload


def _stub_connectors(result=None):
    if result is None:
        result = []
    return {"success": True, "result": result}


def test_sso_list_success(monkeypatch):
    # Arrange env
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    # Stub httpx.get to return connectors
    connectors = [
        {
            "connector_id": "id1",
            "email_domain": "a.example.com",
            "connector_status": "V",
        },
        {
            "connector_id": "id2",
            "email_domain": "b.example.com",
            "connector_status": "DIS",
        },
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_stub_connectors(connectors))

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)

    # Act
    runner = CliRunner()
    result = runner.invoke(app, ["sso", "list", "acc_123"])  # non-interactive

    # Assert
    assert result.exit_code == 0
    assert "Email Domain" in result.output
    assert "a.example.com" in result.output
    assert "b.example.com" in result.output


def test_sso_disable_success(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    connectors = [
        {
            "connector_id": "id1",
            "email_domain": "a.example.com",
            "connector_status": "V",
        },
        {
            "connector_id": "id2",
            "email_domain": "b.example.com",
            "connector_status": "DIS",
        },
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_stub_connectors(connectors))

    captured = {}

    def fake_patch(url, headers, json):  # noqa: ARG001
        captured["url"] = url
        captured["json"] = json
        return FakeResponse({"success": True, "result": {}})

    # Make the interactive prompt deterministic
    class _Select:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            return self._choices[0]  # pick first

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)
    monkeypatch.setattr("cflr.sso.httpx.patch", fake_patch)
    monkeypatch.setattr("cflr.sso.questionary.select", _Select)

    runner = CliRunner()
    result = runner.invoke(
        app, ["sso", "disable", "acc_123"]
    )  # interactive path mocked

    assert result.exit_code == 0
    assert "disabled" in result.output.lower()
    assert captured["json"] == {"sso_connector_status": "DIS"}
    assert captured["url"].endswith("/sso/v2/connectors/id1")


def test_sso_enable_success(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    connectors = [
        {
            "connector_id": "id1",
            "email_domain": "a.example.com",
            "connector_status": "V",
        },
        {
            "connector_id": "id2",
            "email_domain": "b.example.com",
            "connector_status": "DIS",
        },
    ]

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(_stub_connectors(connectors))

    captured = {}

    def fake_patch(url, headers, json):  # noqa: ARG001
        captured["url"] = url
        captured["json"] = json
        return FakeResponse({"success": True, "result": {}})

    class _Select:
        def __init__(self, message, choices):  # noqa: ARG002
            self._choices = list(choices)

        def ask(self):
            # For enable, first disabled one is b.example.com (id2)
            return self._choices[0]

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)
    monkeypatch.setattr("cflr.sso.httpx.patch", fake_patch)
    monkeypatch.setattr("cflr.sso.questionary.select", _Select)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "enable", "acc_123"])  # interactive path mocked

    assert result.exit_code == 0
    assert "enabled" in result.output.lower()
    assert captured["json"] == {"sso_connector_status": "V"}
    assert captured["url"].endswith("/sso/v2/connectors/id2")
