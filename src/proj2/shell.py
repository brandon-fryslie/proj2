"""Shell integration for proj2."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# Default install location for the plugin
DEFAULT_PLUGIN_DIR = Path.home() / '.local' / 'share' / 'proj2'

# Can be overridden via environment variable
PLUGIN_DIR = Path(os.environ.get('PROJ2_PLUGIN_DIR', DEFAULT_PLUGIN_DIR))

SUPPORTED_SHELLS = {'zsh'}


def get_repo_url() -> str | None:
    """Try to detect the git remote URL of this repo."""
    try:
        # Find the repo root relative to this file
        this_file = Path(__file__).resolve()
        repo_root = this_file.parent.parent.parent  # src/proj2/shell.py -> repo root

        result = subprocess.run(
            ['git', 'remote', 'get-url', 'origin'],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def get_plugin_path() -> Path:
    """Get the path to the plugin file."""
    return PLUGIN_DIR / 'proj2.plugin.zsh'


def get_source_line() -> str:
    """Get the source line for .zshrc."""
    return f'source "{get_plugin_path()}"'


def clone_or_update_plugin(repo_url: str) -> bool:
    """Clone or update the plugin repository.

    Returns True on success.
    """
    plugin_dir = PLUGIN_DIR

    if plugin_dir.exists():
        # Update existing
        print(f"Updating {plugin_dir}...")
        result = subprocess.run(
            ['git', 'pull', '--ff-only'],
            cwd=plugin_dir,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"Warning: git pull failed: {result.stderr}", file=sys.stderr)
            # Continue anyway, existing plugin should still work
        return True

    # Clone new
    print(f"Cloning to {plugin_dir}...")
    plugin_dir.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        ['git', 'clone', repo_url, str(plugin_dir)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Error: git clone failed: {result.stderr}", file=sys.stderr)
        return False

    return True


def install_shell_init(shell: str, repo_url: str | None = None) -> int:
    """Install shell integration.

    Clones the repo and adds source line to rc file.
    Returns exit code (0 for success).
    """
    if shell not in SUPPORTED_SHELLS:
        print(f"Unsupported shell: {shell}", file=sys.stderr)
        print(f"Supported shells: {', '.join(SUPPORTED_SHELLS)}", file=sys.stderr)
        return 1

    # Get repo URL
    if repo_url is None:
        repo_url = get_repo_url()

    if repo_url is None:
        print("Error: Could not detect repo URL.", file=sys.stderr)
        print("Please specify with --repo URL", file=sys.stderr)
        return 1

    # Clone or update
    if not clone_or_update_plugin(repo_url):
        return 1

    # Check plugin file exists
    plugin_path = get_plugin_path()
    if not plugin_path.exists():
        print(f"Error: Plugin file not found at {plugin_path}", file=sys.stderr)
        return 1

    # Update rc file
    rc_path = Path.home() / '.zshrc'
    source_line = get_source_line()

    if rc_path.exists():
        content = rc_path.read_text()
        if 'proj2.plugin.zsh' in content or 'proj2 init' in content:
            print(f"proj2 already configured in {rc_path}")
            print(f"Plugin location: {PLUGIN_DIR}")
            return 0

    with rc_path.open('a') as f:
        f.write(f'\n# proj2 - project navigator\n{source_line}\n')

    print(f"Added to {rc_path}:")
    print(f"  {source_line}")
    print()
    print("Restart your shell or run:")
    print(f"  source ~/.zshrc")
    return 0


def print_init_info(shell: str) -> int:
    """Print information about shell initialization."""
    if shell not in SUPPORTED_SHELLS:
        print(f"Unsupported shell: {shell}", file=sys.stderr)
        return 1

    print(f"# Add to ~/.zshrc:")
    print(f"{get_source_line()}")
    print()
    print(f"# Or run: proj2 init zsh --install")
    return 0
