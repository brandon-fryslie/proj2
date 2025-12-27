"""Tests for CLI module."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from proj2.cli import main


class TestCli:
    """Tests for CLI entry point."""

    def test_version(self, capsys: pytest.CaptureFixture[str]) -> None:
        """Test --version flag."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "proj2" in captured.out
        assert "0.1.0" in captured.out

    def test_list_empty(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test --list with empty projects directory."""
        projects_dir = tmp_path / "projects"
        projects_dir.mkdir()
        monkeypatch.setenv("PROJECTS_DIR", str(projects_dir))

        result = main(["--list"])
        assert result == 0

    def test_list_with_projects(
        self, monkeypatch: pytest.MonkeyPatch, temp_projects_dir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test --list with projects."""
        monkeypatch.setenv("PROJECTS_DIR", str(temp_projects_dir))

        result = main(["--list"])
        assert result == 0

        captured = capsys.readouterr()
        assert "project-a" in captured.out
        assert "project-b" in captured.out
        assert "project-c" in captured.out

    def test_path_found(
        self, monkeypatch: pytest.MonkeyPatch, temp_projects_dir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test --path finds existing project."""
        monkeypatch.setenv("PROJECTS_DIR", str(temp_projects_dir))

        result = main(["--path", "project-a"])
        assert result == 0

        captured = capsys.readouterr()
        assert "project-a" in captured.out

    def test_path_not_found(
        self, monkeypatch: pytest.MonkeyPatch, temp_projects_dir: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Test --path with non-existent project."""
        monkeypatch.setenv("PROJECTS_DIR", str(temp_projects_dir))

        result = main(["--path", "nonexistent"])
        assert result == 1

        captured = capsys.readouterr()
        assert "not found" in captured.err.lower()
