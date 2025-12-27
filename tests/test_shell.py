"""Tests for shell integration."""

import pytest

from proj2.shell import (
    get_plugin_path,
    get_source_line,
    install_shell_init,
    print_init_info,
    clone_or_update_plugin,
    PLUGIN_DIR,
)


class TestPrintInitInfo:
    """Tests for print_init_info."""

    def test_zsh_prints_source_line(self, capsys):
        """Should print source line for zsh."""
        result = print_init_info("zsh")
        assert result == 0
        captured = capsys.readouterr()
        assert "source" in captured.out
        assert "proj2.plugin.zsh" in captured.out

    def test_unsupported_shell_returns_error(self, capsys):
        """Should return error for unsupported shells."""
        result = print_init_info("fish")
        assert result == 1
        captured = capsys.readouterr()
        assert "Unsupported shell" in captured.err


class TestGetPluginPath:
    """Tests for get_plugin_path."""

    def test_returns_path_with_plugin_file(self):
        """Should return path ending in proj2.plugin.zsh."""
        path = get_plugin_path()
        assert path.name == "proj2.plugin.zsh"
        assert path.parent == PLUGIN_DIR


class TestGetSourceLine:
    """Tests for get_source_line."""

    def test_returns_source_command(self):
        """Should return a source command."""
        line = get_source_line()
        assert line.startswith('source "')
        assert "proj2.plugin.zsh" in line


class TestInstallShellInit:
    """Tests for install_shell_init."""

    def test_unsupported_shell_returns_error(self, capsys):
        """Should return error for unsupported shells."""
        result = install_shell_init("fish")
        assert result == 1
        captured = capsys.readouterr()
        assert "Unsupported shell" in captured.err

    def test_skips_if_already_installed(self, tmp_path, monkeypatch, capsys):
        """Should skip if already installed."""
        fake_home = tmp_path / "home"
        fake_home.mkdir()
        zshrc = fake_home / ".zshrc"
        zshrc.write_text('source "~/.local/share/proj2/proj2.plugin.zsh"\n')

        # Create fake plugin dir with plugin file
        plugin_dir = tmp_path / "plugins"
        plugin_dir.mkdir()
        (plugin_dir / "proj2.plugin.zsh").write_text("# plugin")

        monkeypatch.setattr("proj2.shell.Path.home", lambda: fake_home)
        monkeypatch.setattr("proj2.shell.PLUGIN_DIR", plugin_dir)

        # Mock clone to succeed
        monkeypatch.setattr("proj2.shell.clone_or_update_plugin", lambda url: True)

        result = install_shell_init("zsh", repo_url="https://example.com/repo.git")
        assert result == 0

        captured = capsys.readouterr()
        assert "already configured" in captured.out
