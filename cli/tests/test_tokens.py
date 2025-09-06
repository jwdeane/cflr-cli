import os
import pytest
from unittest.mock import patch, MagicMock
from typer.testing import CliRunner
import click

from cflr.tokens import (
    app,
    _validate_env_vars,
    _get_auth_headers,
    _get_account_tokens,
    _get_token_info,
)


class TestTokensEnvironmentValidation:
    def test_validate_env_vars_success(self):
        """Test successful environment variable validation"""
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            email, api_key = _validate_env_vars()
            assert email == "test@example.com"
            assert api_key == "test-key"

    def test_validate_env_vars_missing_email(self):
        """Test validation fails when email is missing"""
        with patch.dict(os.environ, {"CLOUDFLARE_API_KEY": "test-key"}, clear=True):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_validate_env_vars_missing_api_key(self):
        """Test validation fails when API key is missing"""
        with patch.dict(
            os.environ, {"CLOUDFLARE_EMAIL": "test@example.com"}, clear=True
        ):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_get_auth_headers_success(self):
        """Test auth headers generation"""
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            headers = _get_auth_headers()
            assert headers == {
                "x-auth-email": "test@example.com",
                "x-auth-key": "test-key",
            }


class TestTokensCommands:
    def test_tokens_help(self):
        """Test that tokens help works without environment variables"""
        runner = CliRunner()
        result = runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "Manage Account-level API Tokens" in result.stdout
        assert "list" in result.stdout
        assert "delete" in result.stdout

    def test_list_missing_env_vars(self):
        """Test that tokens list command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(app, ["list", "test-account"])
            assert result.exit_code == 1

    def test_delete_missing_env_vars(self):
        """Test that tokens delete command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(app, ["delete", "test-account"])
            assert result.exit_code == 1

    @patch("cflr.tokens.httpx.get")
    def test_get_account_tokens_success(self, mock_get):
        """Test successful token retrieval"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "token-123",
                    "name": "Test Token",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2023-01-15T12:00:00Z",
                }
            ],
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = _get_account_tokens("test-account")
            assert len(result) == 1
            assert result[0]["name"] == "Test Token"

    @patch("cflr.tokens.httpx.get")
    def test_get_account_tokens_api_error(self, mock_get):
        """Test token retrieval with API error"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": False,
            "errors": [{"message": "API Error"}],
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            with pytest.raises(click.exceptions.Exit):
                _get_account_tokens("test-account")

    @patch("cflr.tokens.httpx.get")
    def test_list_tokens_success(self, mock_get):
        """Test successful token listing"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "token-123",
                    "name": "Test Token",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2023-01-15T12:00:00Z",
                }
            ],
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(app, ["list", "test-account"])
            assert result.exit_code == 0
            assert "Test Token" in result.stdout
            assert "token-123" in result.stdout
            assert "active" in result.stdout

    @patch("cflr.tokens.httpx.get")
    def test_list_tokens_empty(self, mock_get):
        """Test token listing with no tokens"""
        mock_response = MagicMock()
        mock_response.json.return_value = {"success": True, "result": []}
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(app, ["list", "test-account"])
            assert result.exit_code == 0
            assert "No tokens found" in result.stdout

    @patch("cflr.tokens.httpx.get")
    @patch("cflr.tokens.questionary.checkbox")
    @patch("cflr.tokens.questionary.confirm")
    @patch("cflr.tokens.httpx.delete")
    def test_delete_token_interactive_single_success(
        self, mock_delete, mock_confirm, mock_checkbox, mock_get
    ):
        """Test successful interactive single token deletion"""
        # Mock the GET request for tokens
        mock_get_response = MagicMock()
        mock_get_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "token-123",
                    "name": "Test Token",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2023-01-15T12:00:00Z",
                }
            ],
        }
        mock_get_response.raise_for_status.return_value = mock_get_response
        mock_get.return_value = mock_get_response

        # Mock the user selection (single token) and confirmation
        mock_checkbox.return_value.ask.return_value = [
            "Test Token (token-12...) - active"
        ]
        mock_confirm.return_value.ask.return_value = True

        # Mock the DELETE request
        mock_delete_response = MagicMock()
        mock_delete_response.json.return_value = {"success": True}
        mock_delete_response.raise_for_status.return_value = mock_delete_response
        mock_delete.return_value = mock_delete_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(app, ["delete", "test-account"])
            assert result.exit_code == 0
            assert "Success! Token deleted: token-123" in result.stdout

    @patch("cflr.tokens.httpx.get")
    @patch("cflr.tokens.questionary.checkbox")
    @patch("cflr.tokens.questionary.confirm")
    @patch("cflr.tokens.httpx.delete")
    def test_delete_multiple_tokens_interactive_success(
        self, mock_delete, mock_confirm, mock_checkbox, mock_get
    ):
        """Test successful interactive multiple token deletion"""
        # Mock the GET request for tokens
        mock_get_response = MagicMock()
        mock_get_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "token-123",
                    "name": "Test Token 1",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2023-01-15T12:00:00Z",
                },
                {
                    "id": "token-456",
                    "name": "Test Token 2",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2023-01-15T12:00:00Z",
                },
            ],
        }
        mock_get_response.raise_for_status.return_value = mock_get_response
        mock_get.return_value = mock_get_response

        # Mock the user selection (multiple tokens) and confirmation
        mock_checkbox.return_value.ask.return_value = [
            "Test Token 1 (token-12...) - active",
            "Test Token 2 (token-45...) - active",
        ]
        mock_confirm.return_value.ask.return_value = True

        # Mock the DELETE requests
        mock_delete_response = MagicMock()
        mock_delete_response.json.return_value = {"success": True}
        mock_delete_response.raise_for_status.return_value = mock_delete_response
        mock_delete.return_value = mock_delete_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(app, ["delete", "test-account"])
            assert result.exit_code == 0
            assert "Success! Deleted 2 tokens:" in result.stdout
            assert "token-123" in result.stdout
            assert "token-456" in result.stdout

    @patch("cflr.tokens.httpx.delete")
    @patch("cflr.tokens.questionary.confirm")
    def test_delete_token_direct_success(self, mock_confirm, mock_delete):
        """Test successful direct token deletion with token_id provided"""
        # Mock confirmation
        mock_confirm.return_value.ask.return_value = True

        # Mock the DELETE request
        mock_delete_response = MagicMock()
        mock_delete_response.json.return_value = {"success": True}
        mock_delete_response.raise_for_status.return_value = mock_delete_response
        mock_delete.return_value = mock_delete_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(
                app, ["delete", "test-account", "--token-id", "token-123"]
            )
            assert result.exit_code == 0
            assert "Success! Token deleted: token-123" in result.stdout

    @patch("cflr.tokens.questionary.confirm")
    def test_delete_token_cancelled(self, mock_confirm):
        """Test token deletion cancelled by user"""
        # Mock confirmation as False
        mock_confirm.return_value.ask.return_value = False

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(
                app, ["delete", "test-account", "--token-id", "token-123"]
            )
            assert result.exit_code == 0
            assert "Deletion cancelled" in result.stdout


class TestTokenInfo:
    def test_tokens_info_help(self):
        """Test that tokens info help works without environment variables"""
        runner = CliRunner()
        result = runner.invoke(app, ["info", "--help"])

        assert result.exit_code == 0
        assert (
            "Display detailed information about a specific Account-level API token"
            in result.stdout
        )
        assert "--token-id" in result.stdout

    @patch("cflr.tokens.httpx.get")
    def test_get_token_info_success(self, mock_get):
        """Test successful token info retrieval"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": {
                "id": "token-123",
                "name": "Test Token",
                "status": "active",
                "not_before": "2023-01-01T00:00:00Z",
                "expires_on": "2023-12-31T23:59:59Z",
                "policies": [
                    {
                        "effect": "allow",
                        "permission_groups": [{"id": "zone:read", "name": "Zone Read"}],
                        "resources": {"com.cloudflare.api.account.zone": ["*"]},
                    }
                ],
                "condition": {
                    "request_ip": {
                        "in": ["192.168.1.0/24"],
                        "not_in": ["192.168.1.100/32"],
                    }
                },
            },
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = _get_token_info("test-account", "token-123")
            assert result["name"] == "Test Token"
            assert result["status"] == "active"
            assert len(result["policies"]) == 1
            assert result["policies"][0]["effect"] == "allow"

    @patch("cflr.tokens.httpx.get")
    def test_get_token_info_api_error(self, mock_get):
        """Test token info retrieval with API error"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": False,
            "errors": [{"message": "Token not found"}],
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            with pytest.raises(click.exceptions.Exit):
                _get_token_info("test-account", "invalid-token")

    @patch("cflr.tokens.httpx.get")
    def test_info_command_direct_success(self, mock_get):
        """Test info command with direct token ID"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": {
                "id": "token-123",
                "name": "Test Token",
                "status": "active",
                "not_before": "2023-01-01T00:00:00Z",
                "expires_on": "2023-12-31T23:59:59Z",
                "policies": [
                    {
                        "effect": "allow",
                        "permission_groups": [{"id": "zone:read", "name": "Zone Read"}],
                        "resources": {"com.cloudflare.api.account.zone": ["*"]},
                    }
                ],
            },
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(
                app, ["info", "test-account", "--token-id", "token-123"]
            )
            assert result.exit_code == 0
            assert "Test Token" in result.stdout
            assert "active" in result.stdout
            assert "Token Information" in result.stdout

    @patch("cflr.tokens.httpx.get")
    @patch("cflr.tokens.questionary.select")
    def test_info_command_interactive_success(self, mock_select, mock_get):
        """Test info command with interactive token selection"""
        # Mock the GET request for token list
        mock_list_response = MagicMock()
        mock_list_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "token-123",
                    "name": "Test Token",
                    "status": "active",
                }
            ],
        }

        # Mock the GET request for specific token info
        mock_info_response = MagicMock()
        mock_info_response.json.return_value = {
            "success": True,
            "result": {
                "id": "token-123",
                "name": "Test Token",
                "status": "active",
                "policies": [],
            },
        }

        # Set up raise_for_status for both responses
        mock_list_response.raise_for_status.return_value = mock_list_response
        mock_info_response.raise_for_status.return_value = mock_info_response

        mock_get.side_effect = [mock_list_response, mock_info_response]

        # Mock the user selection
        mock_select.return_value.ask.return_value = "Test Token (token-12...) - active"

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(app, ["info", "test-account"])
            assert result.exit_code == 0
            assert "Test Token" in result.stdout

    def test_info_missing_env_vars(self):
        """Test that info command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(
                app, ["info", "test-account", "--token-id", "token-123"]
            )
            assert result.exit_code == 1

    @patch("cflr.tokens.httpx.get")
    def test_info_command_debug_mode(self, mock_get):
        """Test info command in debug mode"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "result": {"id": "token-123", "name": "Test Token", "status": "active"},
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response

        runner = CliRunner()
        with patch.dict(
            os.environ,
            {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test-key"},
        ):
            result = runner.invoke(
                app, ["info", "test-account", "--token-id", "token-123", "--debug"]
            )
            assert result.exit_code == 0
            # Debug mode should show JSON output
            assert "token-123" in result.stdout
