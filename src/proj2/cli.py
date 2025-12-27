"""Command-line interface for proj2."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from . import __version__
from .fzf import FzfSelector, generate_preview
from .project import ProjectScanner
from .shell import install_shell_init, print_init_info
from .tmux import generate_session_commands, shquote


def handle_preview(selection: str) -> int:
    """Handle --preview flag: generate preview for a project selection.

    Called by fzf preview command.
    """
    from .tmux import get_active_sessions

    scanner = ProjectScanner.from_env()

    # Strip ANSI codes
    clean = re.sub(r"\033\[[0-9;]*m", "", selection)
    # Strip bullet indicator
    clean = clean.lstrip("\u25cf ").strip()
    # Strip git status (after double-space)
    clean = clean.split("  ")[0].strip()

    # Use the scanner's find_project which handles worktrees
    project = scanner.find_project(clean)

    if project:
        active_sessions = get_active_sessions()
        # For worktrees, check if main project has session
        session_name = project.name
        project.has_tmux_session = session_name in active_sessions
        print(generate_preview(project))
        return 0

    # Project not found
    print(f"Project not found: {selection}")
    return 1


def generate_github_commands(project_path: Path) -> list[str]:
    """Generate shell commands to open project in GitHub."""
    return [
        f"cd {shquote(str(project_path))}",
        "gh repo view --web",
    ]


def handle_init(args: argparse.Namespace) -> int:
    """Handle the init subcommand."""
    if args.install:
        return install_shell_init(args.shell, repo_url=args.repo)

    return print_init_info(args.shell)


def main(args: list[str] | None = None) -> int:
    """Main entry point for proj2."""
    parser = argparse.ArgumentParser(
        prog="proj2",
        description="Fast project directory navigator with fzf, git status, and tmux integration",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    # init subcommand
    init_parser = subparsers.add_parser(
        "init",
        help="Output shell integration code",
    )
    init_parser.add_argument(
        "shell",
        choices=["zsh"],
        help="Shell to generate init code for",
    )
    init_parser.add_argument(
        "--install",
        action="store_true",
        help="Clone plugin repo and add source line to rc file",
    )
    init_parser.add_argument(
        "--repo",
        metavar="URL",
        help="Git repository URL (auto-detected if not specified)",
    )

    # Main command arguments (when no subcommand)
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Initial search query",
    )
    parser.add_argument(
        "--preview",
        metavar="SELECTION",
        help="Generate preview for a project (used internally by fzf)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all projects without interactive selection",
    )
    parser.add_argument(
        "--path",
        metavar="PROJECT",
        help="Print path to a project by name",
    )

    parsed = parser.parse_args(args)

    # Handle init subcommand
    if parsed.command == "init":
        return handle_init(parsed)

    # Handle --preview (internal use by fzf)
    if parsed.preview is not None:
        return handle_preview(parsed.preview)

    scanner = ProjectScanner.from_env()

    # Handle --list
    if parsed.list:
        projects = scanner.scan()
        for project in sorted(projects, key=lambda p: p.display_name):
            print(project.display_name)
        return 0

    # Handle --path
    if parsed.path:
        project = scanner.find_project(parsed.path)
        if project:
            print(project.path)
            return 0
        else:
            print(f"Project not found: {parsed.path}", file=sys.stderr)
            return 1

    # Interactive selection
    selector = FzfSelector(scanner)
    project, action = selector.select(initial_query=parsed.query)

    if project is None:
        return 1 if action == "cancel" else 0

    # Generate and output shell commands
    if action == "github":
        commands = generate_github_commands(project.path)
    else:  # action == "cd"
        commands = generate_session_commands(project.path)

    print(" && ".join(commands))
    return 0


if __name__ == "__main__":
    sys.exit(main())
