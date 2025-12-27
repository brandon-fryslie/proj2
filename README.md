# proj2

Fast project directory navigator with fzf, git status, and tmux integration.

## Features

- **Fast project discovery** - Scans configured directories for projects
- **fzf integration** - Fuzzy search through your projects
- **Git status display** - Shows branch, ahead/behind, staged/unstaged/untracked (press CTRL-S)
- **Tmux session management** - Automatically creates/attaches to tmux sessions per project
- **GitHub integration** - Open project in GitHub (press CTRL-G)
- **Active session indicators** - Shows which projects have active tmux sessions

## Installation

```bash
# Using pip
pip install .

# Or with uv
uv pip install .

# Development install
uv pip install -e ".[dev]"
```

## Usage

```bash
# Launch interactive project selector
proj2

# Or use the shorter alias
p2

# Start with an initial search query
proj2 myproject

# List all projects (non-interactive)
proj2 --list

# Get path to a specific project
proj2 --path myproject
```

## Shell Integration

proj2 outputs shell commands that must be evaluated by your shell.

### Installation

```bash
# Clone plugin and update ~/.zshrc
proj2 init zsh --install

# Or manually add to ~/.zshrc
source ~/.local/share/proj2/proj2.plugin.zsh
```

### Features

| Feature | Description |
|---------|-------------|
| `Alt-Shift-P` | Keybinding to run proj2 |
| `proj2 -e` | Insert command into buffer for editing |
| `p2` | Alias for proj2 |
| `$P2_CURRENT` | Set to current project name |
| Tab completion | `proj2 <tab>` completes project names |
| `.p2rc` | Sourced when entering a project |

### Configuration

Set before sourcing the plugin:

```zsh
PROJ2_BIND='^[P'       # Keybinding (empty to disable)
P2_HOOKS_FILE='.p2rc'  # Per-project hooks file
```

### Hooks

Global hooks in `.zshrc`:

```zsh
p2_pre_hook() { echo "Switching..." }
p2_post_hook() { echo "Now in: $P2_CURRENT" }
```

Per-project hooks in `.p2rc`:

```zsh
export NODE_ENV=development
nvm use 18
```

## Configuration

Set the `PROJECTS_DIRS` environment variable to configure where proj2 looks for projects:

```bash
# Multiple directories (colon-separated)
export PROJECTS_DIRS="$HOME/code:$HOME/work:$HOME/personal"

# Or single directory (fallback)
export PROJECTS_DIR="$HOME/projects"
```

If neither is set, proj2 defaults to `~/projects`.

## Key Bindings (in fzf)

| Key | Action |
|-----|--------|
| `CTRL-S` | Load git status for all projects |
| `CTRL-P` | Toggle preview pane |
| `CTRL-G` | Open selected project in GitHub |
| `Enter` | Select project (cd + tmux session) |

## Requirements

- Python 3.10+
- fzf
- git
- tmux (optional, for session management)
- gh CLI (optional, for GitHub integration)

## License

MIT
