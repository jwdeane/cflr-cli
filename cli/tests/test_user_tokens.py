import os
from unittest.mock import Mock, patch

import pytest
import typer
from typer.testing import CliRunner

from cflr.user_tokens import (
    _get_auth_headers,
    _get_user_token_info,
    _get_user_tokens,
    _validate_env_vars,
    app,
)


@pytest.fixture
def mock_env():
    """Mock environment variables"""
    with patch.dict(
        os.environ,
        {"CLOUDFLARE_EMAIL": "test@example.com", "CLOUDFLARE_API_KEY": "test_api_key"},
    ):
        yield


@pytest.fixture
def runner():
    """CLI test runner"""
    return CliRunner()


class TestEnvironmentValidation:
    def test_validate_env_vars_success(self, mock_env):
        """Test successful environment variable validation"""
        email, api_key = _validate_env_vars()
        assert email == "test@example.com"
        assert api_key == "test_api_key"

    def test_validate_env_vars_missing_email(self):
        """Test validation fails when CLOUDFLARE_EMAIL is missing"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_validate_env_vars_missing_api_key(self):
        """Test validation fails when CLOUDFLARE_API_KEY is missing"""
        with patch.dict(os.environ, {"CLOUDFLARE_EMAIL": "test@example.com"}):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_get_auth_headers(self, mock_env):
        """Test auth headers are properly formatted"""
        headers = _get_auth_headers()
        expected = {"x-auth-email": "test@example.com", "x-auth-key": "test_api_key"}
        assert headers == expected


class TestUserTokensAPI:
    @pytest.fixture
    def mock_success_response(self):
        """Mock successful API response"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "user_token_id_1",
                    "name": "User Token 1",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2024-01-01T00:00:00Z",
                }
            ],
        }
        mock_response.raise_for_status.return_value = mock_response
        return mock_response

    @pytest.fixture
    def mock_error_response(self):
        """Mock API error response"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": False,
            "errors": [{"message": "Invalid API token"}],
        }
        mock_response.raise_for_status.return_value = mock_response
        return mock_response

    def test_get_user_tokens_success(self, mock_env, mock_success_response):
        """Test successful user tokens retrieval"""
        with patch("httpx.get", return_value=mock_success_response):
            tokens = _get_user_tokens()
            assert len(tokens) == 1
            assert tokens[0]["id"] == "user_token_id_1"
            assert tokens[0]["name"] == "User Token 1"

    def test_get_user_tokens_api_error(self, mock_env, mock_error_response):
        """Test API error handling in user tokens retrieval"""
        with patch("httpx.get", return_value=mock_error_response):
            with pytest.raises(typer.Exit):
                _get_user_tokens()

    def test_get_user_token_info_success(self, mock_env, mock_success_response):
        """Test successful user token info retrieval"""
        mock_success_response.json.return_value = {
            "success": True,
            "result": {
                "id": "user_token_id_1",
                "name": "User Token 1",
                "status": "active",
                "not_before": "2023-01-01T00:00:00Z",
                "expires_on": "2024-01-01T00:00:00Z",
                "policies": [],
            },
        }
        with patch("httpx.get", return_value=mock_success_response):
            token_info = _get_user_token_info("user_token_id_1")
            assert token_info["id"] == "user_token_id_1"

    def test_get_user_token_info_api_error(self, mock_env, mock_error_response):
        """Test API error handling in user token info retrieval"""
        with patch("httpx.get", return_value=mock_error_response):
            with pytest.raises(typer.Exit):
                _get_user_token_info("user_token_id_1")


class TestListUserTokensCommand:
    def test_list_user_tokens_success(self, mock_env, runner):
        """Test successful user tokens listing"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "user_token_id_1",
                    "name": "User Token 1",
                    "status": "active",
                    "not_before": "2023-01-01T00:00:00Z",
                    "expires_on": "2024-01-01T00:00:00Z",
                }
            ],
        }
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["list"])
            assert result.exit_code == 0
            assert "User Token 1" in result.stdout

    def test_list_user_tokens_empty(self, mock_env, runner):
        """Test listing when no user tokens exist"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True, "result": []}
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["list"])
            assert result.exit_code == 0
            assert "No user tokens found." in result.stdout

    def test_list_user_tokens_debug(self, mock_env, runner):
        """Test debug mode for user tokens listing"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": True,
            "result": [
                {
                    "id": "user_token_id_1",
                    "name": "User Token 1",
                    "status": "active",
                }
            ],
        }
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["list", "--debug"])
            assert result.exit_code == 0


class TestDeleteUserTokenCommand:
    def test_delete_user_token_with_token_id(self, mock_env, runner):
        """Test deleting a specific user token by ID"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True}
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.delete", return_value=mock_response):
            with patch("questionary.confirm") as mock_confirm:
                mock_confirm.return_value.ask.return_value = True
                result = runner.invoke(app, ["delete", "--token-id", "user_token_id_1"])
                assert result.exit_code == 0
                assert "Success! User token deleted" in result.stdout

    def test_delete_user_token_interactive(self, mock_env, runner):
        """Test interactive user token deletion"""
        # Mock user tokens list response
        mock_list_response = Mock()
        mock_list_response.json.return_value = {
            "success": True,
            "result": [
                {"id": "user_token_id_1", "name": "User Token 1", "status": "active"},
                {"id": "user_token_id_2", "name": "User Token 2", "status": "active"},
            ],
        }
        mock_list_response.raise_for_status.return_value = mock_list_response

        # Mock delete response
        mock_delete_response = Mock()
        mock_delete_response.json.return_value = {"success": True}
        mock_delete_response.raise_for_status.return_value = mock_delete_response

        with patch("httpx.get", return_value=mock_list_response):
            with patch("httpx.delete", return_value=mock_delete_response):
                with patch("questionary.checkbox") as mock_checkbox:
                    mock_checkbox.return_value.ask.return_value = [
                        "User Token 1 (user_tok...) - active"
                    ]
                    with patch("questionary.confirm") as mock_confirm:
                        mock_confirm.return_value.ask.return_value = True
                        result = runner.invoke(app, ["delete"])
                        assert result.exit_code == 0
                        assert "Success! User token deleted" in result.stdout

    def test_delete_user_token_cancelled(self, mock_env, runner):
        """Test user token deletion cancellation"""
        with patch("questionary.confirm") as mock_confirm:
            mock_confirm.return_value.ask.return_value = False
            result = runner.invoke(app, ["delete", "--token-id", "user_token_id_1"])
            assert result.exit_code == 0
            assert "Deletion cancelled" in result.stdout

    def test_delete_user_token_no_tokens(self, mock_env, runner):
        """Test user token deletion when no tokens exist"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True, "result": []}
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["delete"])
            assert result.exit_code == 1
            assert "No user tokens found" in result.stdout

    def test_delete_user_token_api_error(self, mock_env, runner):
        """Test user token deletion with API error"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": False,
            "errors": [{"message": "User token not found"}],
        }
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.delete", return_value=mock_response):
            with patch("questionary.confirm") as mock_confirm:
                mock_confirm.return_value.ask.return_value = True
                result = runner.invoke(app, ["delete", "--token-id", "user_token_id_1"])
                assert result.exit_code == 1
                assert "Failed to delete" in result.stdout


class TestUserTokenInfoCommand:
    def test_user_token_info_with_token_id(self, mock_env, runner):
        """Test user token info with specific token ID"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": True,
            "result": {
                "id": "user_token_id_1",
                "name": "User Token 1",
                "status": "active",
                "not_before": "2023-01-01T00:00:00Z",
                "expires_on": "2024-01-01T00:00:00Z",
                "policies": [
                    {
                        "effect": "allow",
                        "permission_groups": [
                            {
                                "id": "user_api_tokens_read",
                                "name": "User API Tokens Read",
                            }
                        ],
                        "resources": {"user": ["*"]},
                    }
                ],
            },
        }
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["info", "--token-id", "user_token_id_1"])
            assert result.exit_code == 0
            assert "User Token Information" in result.stdout

    def test_user_token_info_interactive(self, mock_env, runner):
        """Test interactive user token info selection"""
        # Mock user tokens list response
        mock_list_response = Mock()
        mock_list_response.json.return_value = {
            "success": True,
            "result": [
                {"id": "user_token_id_1", "name": "User Token 1", "status": "active"},
            ],
        }
        mock_list_response.raise_for_status.return_value = mock_list_response

        # Mock token info response
        mock_info_response = Mock()
        mock_info_response.json.return_value = {
            "success": True,
            "result": {
                "id": "user_token_id_1",
                "name": "User Token 1",
                "status": "active",
                "policies": [],
            },
        }
        mock_info_response.raise_for_status.return_value = mock_info_response

        with patch("httpx.get", side_effect=[mock_list_response, mock_info_response]):
            with patch("questionary.select") as mock_select:
                mock_select.return_value.ask.return_value = (
                    "User Token 1 (user_tok...) - active"
                )
                result = runner.invoke(app, ["info"])
                assert result.exit_code == 0
                assert "User Token Information" in result.stdout

    def test_user_token_info_debug(self, mock_env, runner):
        """Test user token info debug mode"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "success": True,
            "result": {"id": "user_token_id_1", "name": "User Token 1"},
        }
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(
                app, ["info", "--token-id", "user_token_id_1", "--debug"]
            )
            assert result.exit_code == 0

    def test_user_token_info_no_tokens(self, mock_env, runner):
        """Test user token info when no tokens exist"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True, "result": []}
        mock_response.raise_for_status.return_value = mock_response

        with patch("httpx.get", return_value=mock_response):
            result = runner.invoke(app, ["info"])
            assert result.exit_code == 1
            assert "No user tokens found" in result.stdout
