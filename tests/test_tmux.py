"""Tests for tmux module."""

from __future__ import annotations

import shutil

import pytest

from proj2.tmux import (
    SessionInfo,
    generate_session_commands,
    get_active_sessions,
    is_inside_tmux,
    is_tmux_available,
    session_exists,
    shquote,
)


class TestTmuxAvailability:
    """Tests for tmux availability checks."""

    def test_is_tmux_available(self) -> None:
        """Test is_tmux_available returns bool based on tmux installation."""
        result = is_tmux_available()
        # This test just verifies the function returns a bool
        # Actual value depends on system
        assert isinstance(result, bool)
        # Verify it matches shutil.which
        assert result == (shutil.which("tmux") is not None)

    def test_is_inside_tmux_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_inside_tmux returns False when not in tmux."""
        monkeypatch.delenv("TMUX", raising=False)
        assert is_inside_tmux() is False

    def test_is_inside_tmux_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_inside_tmux returns True when TMUX env var is set."""
        monkeypatch.setenv("TMUX", "/tmp/tmux-1000/default,12345,0")
        assert is_inside_tmux() is True


class TestSessionInfo:
    """Tests for SessionInfo dataclass."""

    def test_age_seconds_no_created_at(self) -> None:
        """Test age_seconds returns 0 when created_at is not set."""
        info = SessionInfo(name="test")
        assert info.age_seconds == 0

    def test_format_age_minutes(self) -> None:
        """Test format_age for sessions under an hour old."""
        import time

        info = SessionInfo(name="test", created_at=int(time.time()) - 300)
        age = info.format_age()
        assert "m" in age

    def test_format_age_hours(self) -> None:
        """Test format_age for sessions under a day old."""
        import time

        info = SessionInfo(name="test", created_at=int(time.time()) - 7200)
        age = info.format_age()
        assert "h" in age

    def test_format_age_days(self) -> None:
        """Test format_age for sessions over a day old."""
        import time

        info = SessionInfo(name="test", created_at=int(time.time()) - 172800)
        age = info.format_age()
        assert "d" in age


class TestGetActiveSessions:
    """Tests for get_active_sessions function."""

    def test_returns_set(self) -> None:
        """Test get_active_sessions returns a set."""
        result = get_active_sessions()
        assert isinstance(result, set)


class TestShquote:
    """Tests for shell quoting function."""

    def test_simple_string(self) -> None:
        """Test quoting a simple string."""
        assert shquote("hello") == "'hello'"

    def test_string_with_spaces(self) -> None:
        """Test quoting a string with spaces."""
        assert shquote("hello world") == "'hello world'"

    def test_string_with_single_quotes(self) -> None:
        """Test quoting a string containing single quotes."""
        result = shquote("it's a test")
        # The result should be safely evaluable in shell
        assert "it" in result and "s a test" in result

    def test_empty_string(self) -> None:
        """Test quoting an empty string."""
        assert shquote("") == "''"


class TestGenerateSessionCommands:
    """Tests for generate_session_commands function."""

    def test_returns_list(self, tmp_path: pytest.TempPathFactory) -> None:
        """Test that generate_session_commands returns a list."""
        result = generate_session_commands(tmp_path)
        assert isinstance(result, list)
        assert len(result) >= 1

    def test_includes_cd_command(self, tmp_path: pytest.TempPathFactory) -> None:
        """Test that the first command is cd."""
        result = generate_session_commands(tmp_path)
        assert result[0].startswith("cd ")

    def test_uses_project_name_as_session(self, tmp_path: pytest.TempPathFactory) -> None:
        """Test that project directory name is used as session name."""
        result = generate_session_commands(tmp_path)
        # The session name should appear in tmux commands (if tmux available)
        if is_tmux_available() and len(result) > 1:
            session_name = tmp_path.name
            assert any(session_name in cmd for cmd in result[1:])

    def test_custom_session_name(self, tmp_path: pytest.TempPathFactory) -> None:
        """Test using a custom session name."""
        result = generate_session_commands(tmp_path, session_name="custom-name")
        if is_tmux_available() and len(result) > 1:
            assert any("custom-name" in cmd for cmd in result[1:])


@pytest.mark.skipif(not is_tmux_available(), reason="tmux not installed")
class TestTmuxIntegration:
    """Integration tests that require tmux to be installed."""

    def test_session_exists_false(self) -> None:
        """Test session_exists returns False for non-existent session."""
        assert session_exists("proj2-test-nonexistent-12345") is False
