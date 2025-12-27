"""Tests for project module."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from proj2.project import Project, ProjectScanner


class TestProject:
    """Tests for Project dataclass."""

    def test_display_name(self) -> None:
        """Test display_name property."""
        project = Project(
            path=Path("/home/user/projects/myproject"),
            name="myproject",
            parent_name="projects",
        )
        assert project.display_name == "projects/myproject"

    def test_is_git_repo_false(self, tmp_path: Path) -> None:
        """Test is_git_repo returns False for non-git directory."""
        project = Project(
            path=tmp_path,
            name=tmp_path.name,
            parent_name="parent",
        )
        assert project.is_git_repo is False

    def test_is_git_repo_true(self, temp_git_project: Path) -> None:
        """Test is_git_repo returns True for git directory."""
        project = Project(
            path=temp_git_project,
            name=temp_git_project.name,
            parent_name="parent",
        )
        assert project.is_git_repo is True


class TestProjectScanner:
    """Tests for ProjectScanner."""

    def test_from_env_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test from_env with no environment variables set."""
        monkeypatch.delenv("PROJECTS_DIRS", raising=False)
        monkeypatch.delenv("PROJECTS_DIR", raising=False)

        scanner = ProjectScanner.from_env()
        assert len(scanner.project_dirs) == 1
        assert scanner.project_dirs[0] == Path.home() / "projects"

    def test_from_env_projects_dir(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """Test from_env with PROJECTS_DIR set."""
        monkeypatch.delenv("PROJECTS_DIRS", raising=False)
        monkeypatch.setenv("PROJECTS_DIR", str(tmp_path))

        scanner = ProjectScanner.from_env()
        assert len(scanner.project_dirs) == 1
        assert scanner.project_dirs[0] == tmp_path

    def test_from_env_projects_dirs_colon_separated(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """Test from_env with PROJECTS_DIRS (colon-separated) set."""
        dir1 = tmp_path / "dir1"
        dir2 = tmp_path / "dir2"
        dir1.mkdir()
        dir2.mkdir()

        monkeypatch.setenv("PROJECTS_DIRS", f"{dir1}:{dir2}")

        scanner = ProjectScanner.from_env()
        assert len(scanner.project_dirs) == 2
        assert scanner.project_dirs[0] == dir1
        assert scanner.project_dirs[1] == dir2

    def test_from_env_projects_dirs_space_separated(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """Test from_env with PROJECTS_DIRS (space-separated zsh array) set."""
        dir1 = tmp_path / "dir1"
        dir2 = tmp_path / "dir2"
        dir3 = tmp_path / "dir3"
        dir1.mkdir()
        dir2.mkdir()
        dir3.mkdir()

        monkeypatch.setenv("PROJECTS_DIRS", f"{dir1} {dir2} {dir3}")

        scanner = ProjectScanner.from_env()
        assert len(scanner.project_dirs) == 3
        assert scanner.project_dirs[0] == dir1
        assert scanner.project_dirs[1] == dir2
        assert scanner.project_dirs[2] == dir3

    def test_scan_finds_projects(self, temp_projects_dir: Path) -> None:
        """Test scan finds project directories."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir])
        projects = scanner.scan()

        names = {p.name for p in projects}
        assert names == {"project-a", "project-b", "project-c"}

    def test_scan_ignores_hidden_dirs(self, temp_projects_dir: Path) -> None:
        """Test scan ignores hidden directories."""
        (temp_projects_dir / ".hidden-project").mkdir()

        scanner = ProjectScanner(project_dirs=[temp_projects_dir])
        projects = scanner.scan()

        names = {p.name for p in projects}
        assert ".hidden-project" not in names

    def test_scan_ignores_files(self, temp_projects_dir: Path) -> None:
        """Test scan ignores regular files."""
        (temp_projects_dir / "not-a-project.txt").write_text("content")

        scanner = ProjectScanner(project_dirs=[temp_projects_dir])
        projects = scanner.scan()

        names = {p.name for p in projects}
        assert "not-a-project.txt" not in names

    def test_find_project_by_name(self, temp_projects_dir: Path) -> None:
        """Test find_project finds by project name."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir])

        project = scanner.find_project("project-a")
        assert project is not None
        assert project.name == "project-a"

    def test_find_project_by_display_name(self, temp_projects_dir: Path) -> None:
        """Test find_project finds by display name."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir])

        project = scanner.find_project(f"{temp_projects_dir.name}/project-b")
        assert project is not None
        assert project.name == "project-b"

    def test_find_project_not_found(self, temp_projects_dir: Path) -> None:
        """Test find_project returns None for non-existent project."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir])

        project = scanner.find_project("nonexistent")
        assert project is None

    def test_scan_finds_worktrees(self, temp_projects_dir_with_worktrees: Path) -> None:
        """Test scan finds worktrees in project directories."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir_with_worktrees])
        projects = scanner.scan()

        # Should find main projects and worktrees
        names = {p.display_name for p in projects}
        assert "projects/project-a" in names
        assert "projects/project-b" in names

        # Worktrees should have tree emoji and @branch format
        worktree_names = {p.display_name for p in projects if p.worktree_branch}
        assert "🌳projects/project-a@feature-branch" in worktree_names
        assert "🌳projects/project-a@bugfix-123" in worktree_names

    def test_worktree_project_path(self, temp_projects_dir_with_worktrees: Path) -> None:
        """Test that worktree projects have correct paths."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir_with_worktrees])
        projects = scanner.scan()

        # Find a worktree project
        worktree = next((p for p in projects if p.worktree_branch == "feature-branch"), None)
        assert worktree is not None
        assert worktree.path == temp_projects_dir_with_worktrees / "project-a" / ".worktrees" / "feature-branch"

    def test_find_worktree_by_name(self, temp_projects_dir_with_worktrees: Path) -> None:
        """Test find_project can find worktrees by display name."""
        scanner = ProjectScanner(project_dirs=[temp_projects_dir_with_worktrees])

        project = scanner.find_project("project-a@feature-branch")
        assert project is not None
        assert project.worktree_branch == "feature-branch"
