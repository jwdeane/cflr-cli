import os
import sys
import pytest
from unittest.mock import patch, MagicMock
from typer.testing import CliRunner
import httpx
import click

from cflr import sso
from cflr.sso import app, _validate_env_vars, _get_auth_headers, _get_sso_connectors


class TestEnvironmentValidation:
    def test_validate_env_vars_success(self):
        """Test successful environment variable validation"""
        with patch.dict(os.environ, {
            'CLOUDFLARE_EMAIL': 'test@example.com',
            'CLOUDFLARE_API_KEY': 'test-key'
        }):
            email, api_key = _validate_env_vars()
            assert email == 'test@example.com'
            assert api_key == 'test-key'

    def test_validate_env_vars_missing_email(self):
        """Test validation fails when email is missing"""
        with patch.dict(os.environ, {'CLOUDFLARE_API_KEY': 'test-key'}, clear=True):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_validate_env_vars_missing_api_key(self):
        """Test validation fails when API key is missing"""
        with patch.dict(os.environ, {'CLOUDFLARE_EMAIL': 'test@example.com'}, clear=True):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_validate_env_vars_both_missing(self):
        """Test validation fails when both are missing"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(SystemExit):
                _validate_env_vars()

    def test_get_auth_headers_success(self):
        """Test auth headers generation"""
        with patch.dict(os.environ, {
            'CLOUDFLARE_EMAIL': 'test@example.com',
            'CLOUDFLARE_API_KEY': 'test-key'
        }):
            headers = _get_auth_headers()
            assert headers == {
                'x-auth-email': 'test@example.com',
                'x-auth-key': 'test-key'
            }


class TestSSOCommands:
    def test_sso_list_missing_env_vars(self):
        """Test that SSO list command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(app, ["list", "test-account"])
            assert result.exit_code == 1

    def test_sso_enable_missing_env_vars(self):
        """Test that SSO enable command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(app, ["enable", "test-account"])
            assert result.exit_code == 1

    def test_sso_disable_missing_env_vars(self):
        """Test that SSO disable command fails without env vars"""
        runner = CliRunner()
        with patch.dict(os.environ, {}, clear=True):
            result = runner.invoke(app, ["disable", "test-account"])
            assert result.exit_code == 1

    @patch('cflr.sso.httpx.get')
    def test_get_sso_connectors_success(self, mock_get):
        """Test successful SSO connectors retrieval"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'success': True,
            'result': [
                {
                    'connector_id': 'conn-1',
                    'email_domain': 'example.com',
                    'connector_status': 'V'
                }
            ]
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response
        
        with patch.dict(os.environ, {
            'CLOUDFLARE_EMAIL': 'test@example.com',
            'CLOUDFLARE_API_KEY': 'test-key'
        }):
            result = _get_sso_connectors('test-account')
            assert len(result) == 1
            assert result[0]['email_domain'] == 'example.com'

    @patch('cflr.sso.httpx.get')
    def test_get_sso_connectors_api_error(self, mock_get):
        """Test SSO connectors retrieval with API error"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'success': False,
            'errors': [{'message': 'API Error'}]
        }
        mock_response.raise_for_status.return_value = mock_response
        mock_get.return_value = mock_response
        
        with patch.dict(os.environ, {
            'CLOUDFLARE_EMAIL': 'test@example.com',
            'CLOUDFLARE_API_KEY': 'test-key'
        }):
            with pytest.raises(click.exceptions.Exit):
                _get_sso_connectors('test-account')

    @patch('cflr.sso.httpx.get')
    @patch('cflr.sso.questionary.select')
    @patch('cflr.sso.httpx.patch')
    def test_disable_sso_success(self, mock_patch, mock_select, mock_get):
        """Test successful SSO disable"""
        # Mock the GET request for connectors
        mock_get_response = MagicMock()
        mock_get_response.json.return_value = {
            'success': True,
            'result': [
                {
                    'connector_id': 'conn-1',
                    'email_domain': 'example.com',
                    'connector_status': 'V'
                }
            ]
        }
        mock_get_response.raise_for_status.return_value = mock_get_response
        mock_get.return_value = mock_get_response
        
        # Mock the user selection
        mock_select.return_value.ask.return_value = 'example.com'
        
        # Mock the PATCH request
        mock_patch_response = MagicMock()
        mock_patch_response.json.return_value = {'success': True}
        mock_patch_response.raise_for_status.return_value = mock_patch_response
        mock_patch.return_value = mock_patch_response
        
        runner = CliRunner()
        with patch.dict(os.environ, {
            'CLOUDFLARE_EMAIL': 'test@example.com',
            'CLOUDFLARE_API_KEY': 'test-key'
        }):
            result = runner.invoke(app, ["disable", "test-account"])
            assert result.exit_code == 0
            assert "Success, SSO disabled for example.com" in result.stdout