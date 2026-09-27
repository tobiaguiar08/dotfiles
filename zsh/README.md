# ~/.config/zsh

Versioned personal Zsh workflow configuration for a terminal-first development loop.

## What this adds

- **Goose session picker** from the shell (`Ctrl-G`)
- **tmux session picker** from the shell (`Ctrl-]`)
- **project-aware build picker** from the shell (`Alt-B`)
- **recursive file picker** and **directory picker** with fzf (`Ctrl-T`, `Alt-C`)
- **workspace control plane** for registered workspaces (`Alt-O`)
- **learned directory jumps** through zoxide (`z`, `zi`)
- **better rendering defaults** for `ls`, `cat`, plain `less` with `lesspipe` when available, and `tree`
- **opt-in pager helpers** for rendered reads, help, search, logs, and docs (`vless`, `chelp`, `rgp`, `vlog`, `zhelp`)
- **Neovim workspace launchers** for editor + Goose + shell layouts

## Quick start

Reload Zsh after changes:

```zsh
exec zsh
```

Use `zhelp` to open the local cheatsheet in a rendered pager. If `vless` is unavailable, it falls back to plain `less -R`.

## Daily shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl-G` | Open the Goose session picker |
| `Ctrl-]` | Open the tmux session picker |
| `Alt-B` | Open the project-aware build picker |
| `Ctrl-T` | Open the recursive file picker from the current directory |
| `Alt-C` | Open the recursive directory picker and `cd` there |
| `Alt-O` | Open the workspace control plane |

## Daily commands

| Command | Action |
| --- | --- |
| `gsp` | Goose session picker |
| `tsp` | tmux session picker |
| `pbp` | project-aware build picker |
| `wsp` | workspace picker output |
| `wsr` | workspace control plane launcher |
| `vwork [files...]` | open Neovim and restore the workspace layout |
| `vzsh` | open Zsh config in the Neovim workspace layout |
| `vnvim` | open Neovim config in the Neovim workspace layout |
| `z <query>` | zoxide jump |
| `zi` | interactive zoxide picker |
| `ll`, `la`, `lt` | enhanced listing helpers |
| `vless <file>` | rendered paged file viewer |
| `chelp <cmd> [subcommand ...]` | paged command help |
| `rgp <rg args...>` | paged ripgrep with preserved color |
| `vlog <file...>` | paged log viewer with highlighting |
| `zhelp` / `zdocs` | open the local cheatsheet in a rendered pager |

## Quick behavior notes

### Rendering

Default rendering behavior:

- `cat file` uses rendered output for common file-read cases
- plain `less file` stays plain `less`, but enables `lesspipe` file viewing when `lesspipe` is installed and no outer-shell `LESSOPEN` / `LESSCLOSE` is already configured
- `tree` prefers richer tree rendering for common supported invocations
- set `ZSH_RENDER_DISABLE_LESSPIPE=1` before loading the shell config if you want to opt out for a session

Explicit pager helpers:

- `cat file | less` is intentionally not auto-rendered, because forcing ANSI color into every `cat` pipeline would pollute tools like `grep`, `sed`, redirects, and saved files
- use `vless file` for paged rendered viewing
- use `chelp <cmd>` for paged `--help` output
- use `rgp ...` for paged ripgrep results with color preserved through `less`
- use `vlog ...` or `command ... | vlog -` for highlighted log viewing
- use `zhelp` / `zdocs` for quick local docs access through the rendered pager path; if `vless` is unavailable, they fall back to plain `less -R`

### Goose session picker

- `Enter` → open in the current shell
- `Ctrl-T` → open in a new tmux window
- `Ctrl-V` → open in a tmux split
- previews exported chat history
- resumes sessions with `--history`

### tmux session picker

- create a new session from the current query
- attach to a session outside tmux
- switch the current client inside tmux
- detach the current client inside tmux

### Workspace control plane

- `Enter` → `cd` to the workspace
- `Ctrl-T` → open or switch to the workspace tmux session
- `Ctrl-G` → start Goose in the workspace

### Project-aware build picker

- `Enter` → run the selected action in the current shell
- `Ctrl-T` → run the selected action in a new tmux window when inside tmux; otherwise show a guard message
- `Ctrl-V` → run the selected action in a tmux split when inside tmux; otherwise show a guard message
- finds `.project-build.zsh` by searching upward from the current directory
- can expose project-specific targets such as current app, all apps, or app/core combinations
- can add follow-up menus for project-specific actions such as `flash` and `build+flash`
- TSN flash flows now show detected probe/device ids for `jlink` and `linkserver`, so you do not need to type them manually

## Repository layout

```text
~/.config/zsh/
  README.md
  docs/
  init.zsh
  pre-oh-my-zsh.zsh
  workspaces.json
  bin/
  lib/
    docs.zsh
    rendering-core.zsh
    rendering-pager.zsh
    rendering.zsh
    ...
```

## Documentation map

- [`docs/index.md`](docs/index.md) — documentation index
- [`docs/cheatsheet.md`](docs/cheatsheet.md) — quick command and shortcut cheatsheet
- [`docs/architecture.md`](docs/architecture.md) — bootstrap order and structure
- [`docs/terminal-framework-vision.md`](docs/terminal-framework-vision.md) — repo stance and short-, medium-, and long-term direction
- [`docs/project-build-ui-state-model.md`](docs/project-build-ui-state-model.md) — project-build state ownership and UI boundary direction
- [`docs/project-build-centralization.md`](docs/project-build-centralization.md) — tracked-vs-workspace model for project-build definitions
- [`docs/shell-guidelines.md`](docs/shell-guidelines.md) — shell coding and review baseline for this repo
- [`docs/commit-guidelines.md`](docs/commit-guidelines.md) — commit message and patch-structure baseline for this repo
- [`docs/keybindings.md`](docs/keybindings.md) — shortcut and action reference
- [`docs/components/goose.md`](docs/components/goose.md) — Goose session picker
- [`docs/components/tmux.md`](docs/components/tmux.md) — tmux session picker
- [`docs/components/navigation.md`](docs/components/navigation.md) — file picker, directory picker, and zoxide
- [`docs/components/workspaces.md`](docs/components/workspaces.md) — workspace registry and control plane
- [`docs/components/project-build.md`](docs/components/project-build.md) — project-aware build picker
- [`docs/components/nvim-workspace.md`](docs/components/nvim-workspace.md) — Neovim workspace launcher helpers
- [`docs/components/rendering.md`](docs/components/rendering.md) — rendering layer (`eza`, `bat`, `lesspipe`, `vless`, `chelp`, `rgp`, `vlog`, `tree`)

## Notes

- `eza` is preferred over `exa` when both exist.
- `batcat` is supported automatically on Ubuntu.
- workspace definitions live in `~/.config/zsh/workspaces.json`.
- early completion hooks live in `pre-oh-my-zsh.zsh` so they are visible before Oh My Zsh runs `compinit`.
