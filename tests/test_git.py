"""Tests for git module."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from proj2.git import GitStatus, get_git_status, get_last_commit_info, get_remote_url


class TestGitStatus:
    """Tests for GitStatus dataclass."""

    def test_format_time_ago_minutes(self) -> None:
        """Test time formatting for minutes."""
        import time

        status = GitStatus(last_commit_time=int(time.time()) - 300)  # 5 minutes ago
        assert status.format_time_ago() == "5m"

    def test_format_time_ago_hours(self) -> None:
        """Test time formatting for hours."""
        import time

        status = GitStatus(last_commit_time=int(time.time()) - 7200)  # 2 hours ago
        assert status.format_time_ago() == "2h"

    def test_format_time_ago_days(self) -> None:
        """Test time formatting for days."""
        import time

        status = GitStatus(last_commit_time=int(time.time()) - 172800)  # 2 days ago
        assert status.format_time_ago() == "2d"

    def test_format_time_ago_weeks(self) -> None:
        """Test time formatting for weeks."""
        import time

        status = GitStatus(last_commit_time=int(time.time()) - 1209600)  # 2 weeks ago
        assert status.format_time_ago() == "2w"

    def test_format_time_ago_months(self) -> None:
        """Test time formatting for months."""
        import time

        status = GitStatus(last_commit_time=int(time.time()) - 5184000)  # ~2 months ago
        assert status.format_time_ago() == "2mo"

    def test_format_time_ago_no_commit(self) -> None:
        """Test time formatting with no last commit."""
        status = GitStatus()
        assert status.format_time_ago() == ""

    def test_format_ansi_clean_repo(self) -> None:
        """Test ANSI formatting for clean repository."""
        status = GitStatus(
            branch="main",
            remote_name="origin",
            remote_branch="main",
        )
        formatted = status.format_ansi()
        assert "main" in formatted
        assert "origin/main" in formatted

    def test_format_ansi_with_changes(self) -> None:
        """Test ANSI formatting with staged/unstaged changes."""
        status = GitStatus(
            branch="main",
            remote_name="origin",
            remote_branch="main",
            staged=2,
            unstaged=1,
            untracked=3,
        )
        formatted = status.format_ansi()
        assert "S" in formatted  # Staged indicator
        assert "U" in formatted  # Unstaged indicator
        assert "T" in formatted  # Untracked indicator

    def test_format_ansi_ahead_behind(self) -> None:
        """Test ANSI formatting with ahead/behind indicators."""
        status = GitStatus(
            branch="main",
            remote_name="origin",
            remote_branch="main",
            ahead=3,
            behind=2,
        )
        formatted = status.format_ansi()
        assert "+3" in formatted or "+\x1b" in formatted  # Ahead
        assert "-2" in formatted or "-\x1b" in formatted  # Behind

    def test_format_ansi_no_branch(self) -> None:
        """Test ANSI formatting with no branch returns empty string."""
        status = GitStatus()
        assert status.format_ansi() == ""


class TestGetGitStatus:
    """Tests for get_git_status function."""

    def test_non_git_directory(self, tmp_path: Path) -> None:
        """Test get_git_status returns empty status for non-git directory."""
        status = get_git_status(tmp_path)
        assert status.branch == ""

    def test_git_repository(self, temp_git_project: Path) -> None:
        """Test get_git_status returns valid status for git repository."""
        status = get_git_status(temp_git_project)
        assert status.branch in ("main", "master")  # Could be either depending on git config
        assert status.last_commit_time > 0

    def test_git_repository_with_changes(self, temp_git_project_with_changes: Path) -> None:
        """Test get_git_status detects staged and unstaged changes."""
        status = get_git_status(temp_git_project_with_changes)
        assert status.staged == 1  # staged.txt
        assert status.unstaged == 1  # Modified README.md
        assert status.untracked == 1  # untracked.txt


class TestGetLastCommitInfo:
    """Tests for get_last_commit_info function."""

    def test_non_git_directory(self, tmp_path: Path) -> None:
        """Test returns None for non-git directory."""
        result = get_last_commit_info(tmp_path)
        assert result is None

    def test_git_repository(self, temp_git_project: Path) -> None:
        """Test returns commit info for git repository."""
        result = get_last_commit_info(temp_git_project)
        assert result is not None
        time_ago, message = result
        assert "ago" in time_ago or "second" in time_ago or "now" in time_ago
        assert message == "Initial commit"


class TestGetRemoteUrl:
    """Tests for get_remote_url function."""

    def test_non_git_directory(self, tmp_path: Path) -> None:
        """Test returns None for non-git directory."""
        result = get_remote_url(tmp_path)
        assert result is None

    def test_git_repository_no_remote(self, temp_git_project: Path) -> None:
        """Test returns None for repository without remote."""
        result = get_remote_url(temp_git_project)
        assert result is None

    def test_git_repository_with_remote(self, temp_git_project: Path) -> None:
        """Test returns URL for repository with remote."""
        # Add a remote
        subprocess.run(
            ["git", "remote", "add", "origin", "https://github.com/user/repo.git"],
            cwd=temp_git_project,
            capture_output=True,
            check=True,
        )

        result = get_remote_url(temp_git_project)
        assert result is not None
        assert "github.com" in result

    def test_git_repository_ssh_remote(self, temp_git_project: Path) -> None:
        """Test converts SSH URL to HTTPS format."""
        # Add an SSH remote
        subprocess.run(
            ["git", "remote", "add", "origin", "git@github.com:user/repo.git"],
            cwd=temp_git_project,
            capture_output=True,
            check=True,
        )

        result = get_remote_url(temp_git_project)
        assert result is not None
        assert result.startswith("https://")
        assert "github.com" in result
