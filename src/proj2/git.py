"""Git status parsing and formatting."""

from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


# ANSI color codes matching p10k theme
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    META = "\033[38;5;246m"  # grey
    CLEAN = "\033[38;5;76m"  # green
    STAGED = "\033[38;5;40m"  # bright green
    UNSTAGED = "\033[38;5;160m"  # red
    AHEAD = "\033[38;5;39m"  # cyan
    BEHIND = "\033[38;5;178m"  # yellow
    REMOTE = "\033[38;5;28m"  # dark green
    CONFLICT = "\033[38;5;196m"  # bright red


@dataclass
class GitStatus:
    """Parsed git status for a repository."""

    branch: str = ""
    remote_name: str = ""
    remote_branch: str = ""
    ahead: int = 0
    behind: int = 0
    staged: int = 0
    unstaged: int = 0
    untracked: int = 0
    conflicted: int = 0
    last_commit_time: int = 0

    def format_time_ago(self) -> str:
        """Format last commit time as human-readable relative time."""
        if self.last_commit_time <= 0:
            return ""

        diff = int(time.time()) - self.last_commit_time
        if diff < 0:
            diff = 0

        if diff < 3600:
            return f"{diff // 60}m"
        elif diff < 86400:
            return f"{diff // 3600}h"
        elif diff < 604800:
            return f"{diff // 86400}d"
        elif diff < 2592000:
            return f"{diff // 604800}w"
        else:
            return f"{diff // 2592000}mo"

    def format_ansi(self) -> str:
        """Format status as ANSI-colored string matching p10k style."""
        if not self.branch:
            return ""

        parts: list[str] = []

        # Ahead/behind indicators
        if self.behind > 0:
            parts.append(
                f"{Colors.BOLD}{Colors.BEHIND}-{Colors.UNDERLINE}{self.behind}{Colors.RESET}"
            )
        if self.ahead > 0:
            parts.append(
                f"{Colors.BOLD}{Colors.AHEAD}+{Colors.UNDERLINE}{self.ahead}{Colors.RESET}"
            )

        # Branch name (truncate if long)
        display_branch = self.branch
        if len(self.branch) > 20:
            display_branch = f"{self.branch[:8]}...{self.branch[-8:]}"
        parts.append(f"{Colors.CLEAN}{display_branch}{Colors.RESET}")

        # Remote tracking info with SUT flags
        remote_part = f"{Colors.META}[{Colors.REMOTE}"
        if self.remote_branch:
            remote_part += f"{self.remote_name}/{self.remote_branch}"
        else:
            remote_part += f"{Colors.META}local"

        # Staged/Unstaged/Untracked flags
        if self.staged > 0 or self.unstaged > 0 or self.untracked > 0:
            remote_part += f" {Colors.BOLD}"
            if self.staged > 0:
                remote_part += f"{Colors.STAGED}S"
            if self.unstaged > 0:
                remote_part += f"{Colors.UNSTAGED}U"
            if self.untracked > 0:
                remote_part += f"{Colors.META}T"
            remote_part += Colors.RESET

        remote_part += f"{Colors.META}]{Colors.RESET}"
        parts.append(remote_part)

        # Conflicts
        if self.conflicted > 0:
            parts.append(f"{Colors.CONFLICT}~{self.conflicted}{Colors.RESET}")

        # Time since last commit
        time_ago = self.format_time_ago()
        if time_ago:
            parts.append(f"{Colors.META}{time_ago}{Colors.RESET}")

        return " ".join(parts)


def get_git_status(repo_path: Path, timeout: float = 0.5) -> GitStatus:
    """Get git status for a repository.

    Uses a single `git status --porcelain=v1 -b` call for efficiency.
    """
    status = GitStatus()

    git_dir = repo_path / ".git"
    if not git_dir.is_dir():
        return status

    try:
        # Get branch name
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return status
        status.branch = result.stdout.strip()

        # Get status with branch info in one call
        result = subprocess.run(
            ["git", "status", "--porcelain=v1", "-b"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            return status

        lines = result.stdout.splitlines()
        if not lines:
            return status

        # Parse header line: ## branch...origin/branch [ahead 1, behind 2]
        header = lines[0]

        # Extract ahead/behind
        ahead_match = re.search(r"\[ahead (\d+)", header)
        if ahead_match:
            status.ahead = int(ahead_match.group(1))

        behind_match = re.search(r"behind (\d+)", header)
        if behind_match:
            status.behind = int(behind_match.group(1))

        # Extract remote tracking branch
        remote_match = re.search(r"\.\.\.([^\s\[]+)", header)
        if remote_match:
            tracking = remote_match.group(1)
            if "/" in tracking:
                status.remote_name, status.remote_branch = tracking.split("/", 1)
            else:
                status.remote_branch = tracking

        # If no remote from header, try git config
        if not status.remote_name and status.branch:
            result = subprocess.run(
                ["git", "config", "--get", f"branch.{status.branch}.remote"],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            if result.returncode == 0:
                status.remote_name = result.stdout.strip()

        # Parse file status lines
        for line in lines[1:]:
            if not line or len(line) < 2:
                continue

            index_status = line[0]
            worktree_status = line[1]

            # Staged changes (index has modification)
            if index_status in "MADRC":
                status.staged += 1

            # Unstaged changes (worktree has modification)
            if worktree_status in "MD":
                status.unstaged += 1

            # Untracked files
            if line.startswith("??"):
                status.untracked += 1

            # Conflicts
            if line.startswith("UU") or line.startswith("AA") or line.startswith("DD"):
                status.conflicted += 1

        # Get last commit time
        result = subprocess.run(
            ["git", "log", "-1", "--format=%ct"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode == 0 and result.stdout.strip().isdigit():
            status.last_commit_time = int(result.stdout.strip())

    except subprocess.TimeoutExpired:
        pass
    except (OSError, subprocess.SubprocessError):
        pass

    return status


def get_remote_url(repo_path: Path) -> str | None:
    """Get the remote origin URL for a repository."""
    try:
        result = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
        if result.returncode == 0:
            url = result.stdout.strip()
            # Convert git@ to https for display
            if url.startswith("git@"):
                url = url[4:]  # Remove 'git@'
                url = url.replace(":", "/", 1)
                url = f"https://{url}"
                if url.endswith(".git"):
                    url = url[:-4]
            return url
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
        pass
    return None


def get_last_commit_info(repo_path: Path) -> tuple[str, str] | None:
    """Get last commit time (relative) and message."""
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%ar|%s"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split("|", 1)
            if len(parts) == 2:
                time_ago, message = parts
                # Truncate long messages
                if len(message) > 60:
                    message = message[:57] + "..."
                return time_ago, message
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
        pass
    return None
