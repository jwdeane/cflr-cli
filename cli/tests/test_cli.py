import subprocess
import pytest
from typer.testing import CliRunner
from cflr.cli import app


class TestCLI:
    def test_cli_help_no_env_vars(self):
        """Test that CLI help works without environment variables"""
        runner = CliRunner()
        result = runner.invoke(app, ["--help"])
        
        assert result.exit_code == 0
        assert "Usage:" in result.stdout
        assert "Toggle configured SSO email domains" in result.stdout

    def test_cli_no_args_shows_help(self):
        """Test that CLI with no args shows help due to no_args_is_help=True"""
        runner = CliRunner()
        result = runner.invoke(app, [])
        
        # When no_args_is_help=True, Typer exits with code 2
        assert result.exit_code == 2
        assert "Usage:" in result.stdout

    def test_sso_help_no_env_vars(self):
        """Test that SSO help works without environment variables"""
        runner = CliRunner()
        result = runner.invoke(app, ["sso", "--help"])
        
        assert result.exit_code == 0
        assert "Toggle configured SSO email domain(s)" in result.stdout
        assert "Global API Key authentication required" in result.stdout
        assert "disable" in result.stdout
        assert "enable" in result.stdout
        assert "list" in result.stdout

    def test_sso_no_args_shows_help(self):
        """Test that SSO with no args shows help"""
        runner = CliRunner()
        result = runner.invoke(app, ["sso"])
        
        # When no_args_is_help=True, Typer exits with code 2
        assert result.exit_code == 2
        assert "Toggle configured SSO email domain(s)" in result.stdout

    def test_cli_integration_help(self):
        """Integration test using actual CLI command"""
        result = subprocess.run(
            ["uv", "run", "cflr", "--help"], 
            cwd="/Users/jd/dev/cloudflare/cflr-cli-claude/cli",
            capture_output=True, 
            text=True
        )
        
        assert result.returncode == 0
        assert "Usage: cflr" in result.stdout
        assert "sso" in result.stdout

    def test_sso_integration_help(self):
        """Integration test for SSO help using actual CLI command"""
        result = subprocess.run(
            ["uv", "run", "cflr", "sso", "--help"], 
            cwd="/Users/jd/dev/cloudflare/cflr-cli-claude/cli",
            capture_output=True, 
            text=True
        )
        
        assert result.returncode == 0
        assert "Toggle configured SSO email domain(s)" in result.stdout
        assert "disable" in result.stdout