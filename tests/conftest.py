"""Pytest fixtures for proj2 tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def temp_projects_dir(tmp_path: Path) -> Path:
    """Create a temporary projects directory with some test projects."""
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()

    # Create some test project directories
    (projects_dir / "project-a").mkdir()
    (projects_dir / "project-b").mkdir()
    (projects_dir / "project-c").mkdir()

    return projects_dir


@pytest.fixture
def temp_projects_dir_with_worktrees(tmp_path: Path) -> Path:
    """Create a temporary projects directory with worktrees."""
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()

    # Create a project with worktrees
    project_a = projects_dir / "project-a"
    project_a.mkdir()

    # Create .worktrees directory with some branches
    worktrees = project_a / ".worktrees"
    worktrees.mkdir()
    (worktrees / "feature-branch").mkdir()
    (worktrees / "bugfix-123").mkdir()

    # Create another project without worktrees
    (projects_dir / "project-b").mkdir()

    return projects_dir


@pytest.fixture
def temp_git_project(tmp_path: Path) -> Path:
    """Create a temporary project with an initialized git repository."""
    project_dir = tmp_path / "git-project"
    project_dir.mkdir()

    # Initialize git repo
    subprocess.run(["git", "init"], cwd=project_dir, capture_output=True, check=True)
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )

    # Create initial commit
    (project_dir / "README.md").write_text("# Test Project\n")
    subprocess.run(["git", "add", "."], cwd=project_dir, capture_output=True, check=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"],
        cwd=project_dir,
        capture_output=True,
        check=True,
    )

    return project_dir


@pytest.fixture
def temp_git_project_with_changes(temp_git_project: Path) -> Path:
    """Create a git project with staged and unstaged changes."""
    # Create a staged file
    (temp_git_project / "staged.txt").write_text("staged content")
    subprocess.run(
        ["git", "add", "staged.txt"], cwd=temp_git_project, capture_output=True, check=True
    )

    # Create an unstaged modification
    (temp_git_project / "README.md").write_text("# Modified\n")

    # Create an untracked file
    (temp_git_project / "untracked.txt").write_text("untracked content")

    return temp_git_project
