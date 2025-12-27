"""Tmux session management."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


def is_tmux_available() -> bool:
    """Check if tmux is installed."""
    return shutil.which("tmux") is not None


def is_inside_tmux() -> bool:
    """Check if we're running inside a tmux session."""
    return bool(os.environ.get("TMUX"))


def get_active_sessions() -> set[str]:
    """Get set of active tmux session names."""
    if not is_tmux_available():
        return set()

    try:
        result = subprocess.run(
            ["tmux", "list-sessions", "-F", "#{session_name}"],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if result.returncode == 0:
            return {s.strip() for s in result.stdout.splitlines() if s.strip()}
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
        pass

    return set()


def session_exists(name: str) -> bool:
    """Check if a tmux session with the given name exists."""
    if not is_tmux_available():
        return False

    try:
        result = subprocess.run(
            ["tmux", "has-session", "-t", name],
            capture_output=True,
            timeout=2.0,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
        return False


@dataclass
class SessionInfo:
    """Information about a tmux session."""

    name: str
    created_at: int = 0
    window_count: int = 0

    @property
    def age_seconds(self) -> int:
        """Session age in seconds."""
        if self.created_at <= 0:
            return 0
        return max(0, int(time.time()) - self.created_at)

    def format_age(self) -> str:
        """Format session age as human-readable string."""
        age = self.age_seconds
        days = age // 86400
        hours = (age % 86400) // 3600
        mins = (age % 3600) // 60

        if days > 0:
            return f"{days}d {hours}h {mins}m"
        elif hours > 0:
            return f"{hours}h {mins}m"
        else:
            return f"{mins}m"


def get_session_info(name: str) -> SessionInfo | None:
    """Get information about a specific tmux session."""
    if not session_exists(name):
        return None

    info = SessionInfo(name=name)

    try:
        result = subprocess.run(
            ["tmux", "display-message", "-p", "-t", name, "#{session_created}"],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        if result.returncode == 0 and result.stdout.strip().isdigit():
            info.created_at = int(result.stdout.strip())
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
        pass

    return info


def shquote(s: str) -> str:
    """Quote a string for safe use in shell commands."""
    # Use single quotes and escape any single quotes within
    return "'" + s.replace("'", "'\"'\"'") + "'"


def generate_session_commands(project_path: Path, session_name: str | None = None) -> list[str]:
    """Generate shell commands to create/attach to a tmux session.

    Args:
        project_path: Path to the project directory
        session_name: Session name (defaults to directory name)

    Returns:
        List of shell commands to execute
    """
    if session_name is None:
        session_name = project_path.name

    commands: list[str] = []
    path_quoted = shquote(str(project_path))
    name_quoted = shquote(session_name)

    # Change to project directory
    commands.append(f"cd {path_quoted}")

    if not is_tmux_available():
        # No tmux, just cd
        return commands

    # Reload tmux config if it exists
    tmux_conf = Path.home() / ".tmux.conf"
    if tmux_conf.exists():
        commands.append(f"tmux source-file {shquote(str(tmux_conf))} 2>/dev/null || true")

    inside_tmux = is_inside_tmux()

    if session_exists(session_name):
        # Attach to existing session
        if inside_tmux:
            commands.append(f"tmux switch-client -t {name_quoted}")
        else:
            commands.append(f"tmux attach-session -t {name_quoted}")
    else:
        # Create new session
        clod_available = shutil.which("clod") is not None

        if clod_available:
            # Create session with clod in first window
            commands.append(
                f"tmux new-session -s {name_quoted} -c {path_quoted} -d -n clod clod"
            )
            # Add second window with shell
            commands.append(
                f"tmux new-window -t {name_quoted} -c {path_quoted} -n shell"
            )
            # Select the shell window
            commands.append(f"tmux select-window -t {name_quoted}:shell")
            # Attach/switch to session
            if inside_tmux:
                commands.append(f"tmux switch-client -t {name_quoted}")
            else:
                commands.append(f"tmux attach-session -t {name_quoted}")
        else:
            # Create session directly
            if inside_tmux:
                commands.append(
                    f"tmux new-session -s {name_quoted} -c {path_quoted} -d"
                )
                commands.append(f"tmux switch-client -t {name_quoted}")
            else:
                commands.append(
                    f"tmux new-session -s {name_quoted} -c {path_quoted}"
                )

    return commands


def create_or_attach_session(project_path: Path, session_name: str | None = None) -> bool:
    """Create a new tmux session or attach to existing one.

    Args:
        project_path: Path to the project directory
        session_name: Session name (defaults to directory name)

    Returns:
        True if successful, False otherwise
    """
    if not is_tmux_available():
        print("Error: tmux is not installed")
        return False

    if session_name is None:
        session_name = project_path.name

    inside_tmux = is_inside_tmux()

    # Reload tmux config if it exists
    tmux_conf = Path.home() / ".tmux.conf"
    if tmux_conf.exists():
        try:
            subprocess.run(
                ["tmux", "source-file", str(tmux_conf)],
                capture_output=True,
                timeout=2.0,
            )
        except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError):
            pass

    if session_exists(session_name):
        # Attach to existing session
        print(f"Switching to tmux session: {session_name}")
        if inside_tmux:
            os.execlp("tmux", "tmux", "switch-client", "-t", session_name)
        else:
            os.execlp("tmux", "tmux", "attach-session", "-t", session_name)
    else:
        # Create new session
        print(f"Creating new tmux session: {session_name}")

        # Check if clod is available
        clod_available = shutil.which("clod") is not None

        if clod_available:
            # Create session with clod in first window
            subprocess.run(
                [
                    "tmux",
                    "new-session",
                    "-s",
                    session_name,
                    "-c",
                    str(project_path),
                    "-d",
                    "-n",
                    "clod",
                    "clod",
                ],
                check=True,
            )
            # Add second window with shell
            subprocess.run(
                [
                    "tmux",
                    "new-window",
                    "-t",
                    session_name,
                    "-c",
                    str(project_path),
                    "-n",
                    "shell",
                ],
                check=True,
            )
            # Select the shell window
            subprocess.run(
                ["tmux", "select-window", "-t", f"{session_name}:shell"],
                check=True,
            )
            # Attach/switch to session
            if inside_tmux:
                os.execlp("tmux", "tmux", "switch-client", "-t", session_name)
            else:
                os.execlp("tmux", "tmux", "attach-session", "-t", session_name)
        else:
            # Create session directly (attach or switch based on context)
            if inside_tmux:
                subprocess.run(
                    [
                        "tmux",
                        "new-session",
                        "-s",
                        session_name,
                        "-c",
                        str(project_path),
                        "-d",
                    ],
                    check=True,
                )
                os.execlp("tmux", "tmux", "switch-client", "-t", session_name)
            else:
                os.execlp(
                    "tmux",
                    "tmux",
                    "new-session",
                    "-s",
                    session_name,
                    "-c",
                    str(project_path),
                )

    return True
