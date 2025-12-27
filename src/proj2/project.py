"""Project discovery and management."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Project:
    """Represents a project directory."""

    path: Path
    name: str
    parent_name: str
    mtime: float = 0.0
    has_tmux_session: bool = False
    git_status: str = ""
    worktree_branch: str | None = None

    @property
    def display_name(self) -> str:
        """Display name in format 'parent/project' or '🌳parent/project@branch' for worktrees."""
        if self.worktree_branch:
            return f"🌳{self.parent_name}/{self.name}@{self.worktree_branch}"
        return f"{self.parent_name}/{self.name}"

    @property
    def is_git_repo(self) -> bool:
        """Check if this project is a git repository."""
        return (self.path / ".git").is_dir()


@dataclass
class ProjectScanner:
    """Scans directories for projects."""

    project_dirs: list[Path] = field(default_factory=list)

    @classmethod
    def from_env(cls) -> ProjectScanner:
        """Create scanner from environment variables.

        Checks PROJECTS_DIRS first (space-separated for zsh arrays, or colon-separated),
        then PROJECTS_DIR (single path), falls back to ~/projects.
        """
        dirs: list[Path] = []

        if projects_dirs := os.environ.get("PROJECTS_DIRS"):
            # Support both space-separated (zsh array) and colon-separated (PATH-style)
            # Use space if present, otherwise try colon
            if " " in projects_dirs:
                parts = projects_dirs.split()
            else:
                parts = projects_dirs.split(":")

            for d in parts:
                d = d.strip()
                if d:
                    dirs.append(Path(d).expanduser())
        elif projects_dir := os.environ.get("PROJECTS_DIR"):
            dirs.append(Path(projects_dir).expanduser())
        else:
            dirs.append(Path.home() / "projects")

        return cls(project_dirs=dirs)

    def scan(self) -> list[Project]:
        """Scan all project directories and return list of projects.

        Also finds worktrees in <project>/.worktrees/<branch>/ directories.

        Projects are returned sorted by:
        1. Active tmux sessions first
        2. Then by modification time (most recent first)
        """
        projects: list[Project] = []

        for base_dir in self.project_dirs:
            if not base_dir.is_dir():
                continue

            parent_name = base_dir.name

            for entry in base_dir.iterdir():
                if not entry.is_dir():
                    continue
                if entry.name.startswith("."):
                    continue

                try:
                    mtime = entry.stat().st_mtime
                except OSError:
                    mtime = 0.0

                # Add the main project
                projects.append(
                    Project(
                        path=entry,
                        name=entry.name,
                        parent_name=parent_name,
                        mtime=mtime,
                    )
                )

                # Check for worktrees in .worktrees/ directory
                worktrees_dir = entry / ".worktrees"
                if worktrees_dir.is_dir():
                    for worktree in worktrees_dir.iterdir():
                        if not worktree.is_dir():
                            continue
                        if worktree.name.startswith("."):
                            continue

                        try:
                            wt_mtime = worktree.stat().st_mtime
                        except OSError:
                            wt_mtime = 0.0

                        projects.append(
                            Project(
                                path=worktree,
                                name=entry.name,
                                parent_name=parent_name,
                                mtime=wt_mtime,
                                worktree_branch=worktree.name,
                            )
                        )

        return projects

    def find_project(self, name: str) -> Project | None:
        """Find a project by name.

        Supports formats:
        - 'project' - just project name
        - 'parent/project' - with parent directory
        - 'project@branch' - worktree by project and branch
        - 'parent/project@branch' - worktree with parent
        - '🌳parent/project@branch' - full display name with emoji
        """
        projects = self.scan()

        # Strip emoji prefix if present
        search_name = name.lstrip("🌳")

        # Try exact match on display_name first (with or without emoji)
        for p in projects:
            if p.display_name == name or p.display_name.lstrip("🌳") == search_name:
                return p

        # Check for worktree format: project@branch or parent/project@branch
        if "@" in search_name:
            parts = search_name.split("@", 1)
            project_part = parts[0]
            branch = parts[1]

            for p in projects:
                if p.worktree_branch == branch:
                    # Match by project name or display name (without branch)
                    if p.name == project_part or f"{p.parent_name}/{p.name}" == project_part:
                        return p

        # Try match on just project name (non-worktree only)
        for p in projects:
            if p.name == name and not p.worktree_branch:
                return p

        return None
