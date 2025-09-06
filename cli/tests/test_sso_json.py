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


def test_sso_list_json(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_EMAIL", "user@example.com")
    monkeypatch.setenv("CLOUDFLARE_API_KEY", "abc123")

    def fake_get(url, headers):  # noqa: ARG001
        return FakeResponse(
            _ok(
                [
                    {
                        "connector_id": "id1",
                        "email_domain": "a.com",
                        "connector_status": "V",
                    }
                ]
            )
        )

    monkeypatch.setattr("cflr.sso.httpx.get", fake_get)

    runner = CliRunner()
    result = runner.invoke(app, ["sso", "list", "acc", "--json"])  # json output

    assert result.exit_code == 0
    assert '"email_domain": "a.com"' in result.output
