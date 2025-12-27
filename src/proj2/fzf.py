"""FZF interface for project selection."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .git import Colors, get_git_status, get_last_commit_info, get_remote_url
from .project import Project, ProjectScanner
from .tmux import get_active_sessions, get_session_info


def is_fzf_available() -> bool:
    """Check if fzf is installed."""
    return shutil.which("fzf") is not None


def format_project_line(project: Project, include_git_status: bool = False) -> str:
    """Format a project for display in fzf.

    Args:
        project: The project to format
        include_git_status: Whether to include git status info

    Returns:
        Formatted display string
    """
    parts: list[str] = []

    # Active session indicator
    if project.has_tmux_session:
        parts.append(f"{Colors.STAGED}\u25cf{Colors.RESET}")

    # Project display name
    parts.append(project.display_name)

    # Git status (if requested and available)
    if include_git_status and project.git_status:
        parts.append(f" {project.git_status}")

    return " ".join(parts)


def generate_preview(project: Project) -> str:
    """Generate preview content for a project.

    Args:
        project: The project to preview

    Returns:
        Formatted preview string
    """
    lines: list[str] = []

    # Path
    lines.append(f"\U0001f4c1 Path: {project.path}")
    lines.append("")

    # Tmux session info
    if project.has_tmux_session:
        session_info = get_session_info(project.name)
        if session_info:
            lines.append(f"\U0001f5a5\ufe0f  Tmux Session: {project.name}")
            lines.append(f"   Alive for: {session_info.format_age()}")
            lines.append("")

    # Git status
    if project.is_git_repo:
        status = get_git_status(project.path, timeout=2.0)
        if status.branch:
            lines.append(f"\U0001f4ca {status.format_ansi()}")
            lines.append("")

            # Last commit
            commit_info = get_last_commit_info(project.path)
            if commit_info:
                time_ago, message = commit_info
                lines.append(f"{Colors.META}Last commit:{Colors.RESET} {time_ago}")
                lines.append(f'{Colors.META}"{message}"{Colors.RESET}')
                lines.append("")

            # Remote URL
            remote_url = get_remote_url(project.path)
            if remote_url:
                lines.append(f"{Colors.META}Remote:{Colors.RESET} {remote_url}")
                lines.append("")

    return "\n".join(lines)


class FzfSelector:
    """Interactive fzf-based project selector."""

    def __init__(self, scanner: ProjectScanner):
        self.scanner = scanner
        self.projects: list[Project] = []
        self._project_map: dict[str, Project] = {}

    def _load_projects(self) -> None:
        """Load and sort projects."""
        self.projects = self.scanner.scan()
        active_sessions = get_active_sessions()

        # Mark projects with active tmux sessions
        for project in self.projects:
            project.has_tmux_session = project.name in active_sessions

        # Sort: active sessions first, then by mtime descending
        self.projects.sort(key=lambda p: (not p.has_tmux_session, -p.mtime))

        # Build lookup map
        self._project_map.clear()
        for project in self.projects:
            line = format_project_line(project, include_git_status=False)
            self._project_map[line] = project
            # Also store with git status for lookup after CTRL-S
            self._project_map[project.display_name] = project
            self._project_map[f"\u25cf {project.display_name}"] = project

    def _load_git_status(self) -> None:
        """Load git status for all projects (called via CTRL-S)."""
        for project in self.projects:
            if project.is_git_repo:
                status = get_git_status(project.path, timeout=0.5)
                project.git_status = status.format_ansi()

    def _get_lines(self, with_git_status: bool = False) -> list[str]:
        """Get formatted lines for fzf input."""
        lines: list[str] = []
        for project in self.projects:
            line = format_project_line(project, include_git_status=with_git_status)
            self._project_map[line] = project
            lines.append(line)
        return lines

    def find_project_from_selection(self, selection: str) -> Project | None:
        """Find project from fzf selection string."""
        # Direct lookup
        if selection in self._project_map:
            return self._project_map[selection]

        # Strip ANSI codes and try again
        import re

        clean = re.sub(r"\033\[[0-9;]*m", "", selection)
        if clean in self._project_map:
            return self._project_map[clean]

        # Try stripping the bullet and git status
        clean = clean.lstrip("\u25cf ").split("  ")[0].strip()
        if clean in self._project_map:
            return self._project_map[clean]

        # Try matching by project name
        for project in self.projects:
            if project.name in clean or project.display_name in clean:
                return project

        return None

    def select(self, initial_query: str = "") -> tuple[Project | None, str]:
        """Run fzf selector and return selected project and action.

        Args:
            initial_query: Initial search query

        Returns:
            Tuple of (selected project or None, action string)
            Actions: "cd", "github", "cancel"
        """
        if not is_fzf_available():
            print("Error: fzf is not installed. Please install fzf to use proj2.", file=sys.stderr)
            return None, "cancel"

        self._load_projects()

        if not self.projects:
            dirs = ", ".join(str(d) for d in self.scanner.project_dirs)
            print(f"No projects found in: {dirs}", file=sys.stderr)
            return None, "cancel"

        # Create temp files for the list and preview script
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            lines = self._get_lines(with_git_status=False)
            f.write("\n".join(lines))
            list_file = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            lines_with_status = self._get_lines(with_git_status=True)
            f.write("\n".join(lines_with_status))
            status_file = f.name

        # Create a marker file for github action
        github_file = Path(tempfile.gettempdir()) / "proj2-github"
        github_file.unlink(missing_ok=True)

        try:
            # Get the path to our own executable for preview/reload
            proj2_exe = shutil.which("proj2") or sys.executable

            # Build preview command - calls proj2 --preview
            preview_cmd = f"{proj2_exe} --preview {{}}"
            if proj2_exe == sys.executable:
                preview_cmd = f"{sys.executable} -m proj2 --preview {{}}"

            # Build reload command for CTRL-S
            reload_cmd = f"cat {status_file}"

            # Run fzf
            result = subprocess.run(
                [
                    "fzf",
                    "--ansi",
                    "--height=60%",
                    "--reverse",
                    "--prompt=Project: ",
                    f"--query={initial_query}",
                    "--header=CTRL-S=git status  CTRL-P=preview  CTRL-G=github",
                    f"--bind=ctrl-s:reload:{reload_cmd}",
                    "--bind=ctrl-p:toggle-preview",
                    f"--bind=ctrl-g:execute-silent(echo {{}} > {github_file})+accept",
                    f"--preview={preview_cmd}",
                    "--preview-window=right:50%:wrap",
                    "--select-1",
                    "--exit-0",
                ],
                input="\n".join(lines),
                capture_output=True,
                text=True,
            )

            # Check for github action
            if github_file.exists():
                selection = github_file.read_text().strip()
                github_file.unlink(missing_ok=True)
                project = self.find_project_from_selection(selection)
                return project, "github"

            if result.returncode != 0:
                return None, "cancel"

            selection = result.stdout.strip()
            if not selection:
                return None, "cancel"

            project = self.find_project_from_selection(selection)
            return project, "cd"

        finally:
            # Cleanup temp files
            Path(list_file).unlink(missing_ok=True)
            Path(status_file).unlink(missing_ok=True)
            github_file.unlink(missing_ok=True)
