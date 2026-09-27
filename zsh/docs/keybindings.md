# Keybindings reference

## Global shell shortcuts

These shortcuts are intended to be used at a fresh interactive Zsh prompt.

| Shortcut | Action | Notes |
| --- | --- | --- |
| `Ctrl-G` | Open the Goose session picker | Launches `gsp` through `accept-line` |
| `Ctrl-]` | Open the tmux session picker | Launches `tsp` through `accept-line` |
| `Alt-B` | Open the project-aware build picker | Launches `pbp` through `accept-line` |
| `Ctrl-T` | Open the recursive file picker | Inserts selected file path(s) into the current command line |
| `Alt-C` | Open the recursive directory picker | Changes the current shell directory |
| `Alt-O` | Open the workspace control plane | Supports `cd`, tmux, and Goose actions |
| `vwork [files...]` | Open Neovim with the workspace layout | Shell command, not a ZLE widget |
| `vzsh` | Open the modular zsh config in the Neovim workspace | Shell command |
| `vnvim` | Open the Neovim config in the Neovim workspace | Shell command |
| `zhelp` / `zdocs` | Open the local cheatsheet in a rendered pager | Shell command |

## Preview scrolling

All custom fzf pickers support:

| Shortcut | Action |
| --- | --- |
| `Alt-J` | Scroll preview down one line |
| `Alt-K` | Scroll preview up one line |
| `Ctrl-F` | Scroll preview down one page |
| `Ctrl-B` | Scroll preview up one page |

## Picker-local actions

### Goose session picker

| Shortcut | Action |
| --- | --- |
| `Enter` | Open in the current shell |
| `Ctrl-T` | Open in a new tmux window |
| `Ctrl-V` | Open in a tmux split |

### tmux session picker

| Shortcut | Action |
| --- | --- |
| `Enter` | Attach / switch / create |

### Workspace control plane

| Shortcut | Action |
| --- | --- |
| `Enter` | `cd` to the workspace |
| `Ctrl-T` | Open or switch the workspace tmux session |
| `Ctrl-G` | Start Goose in the workspace |

### Project-aware build picker

| Shortcut | Action |
| --- | --- |
| `Enter` | Run the selected action in the current shell |
| `Ctrl-T` | Run the selected action in a new tmux window when inside tmux; otherwise show a guard message |
| `Ctrl-V` | Run the selected action in a tmux split when inside tmux; otherwise show a guard message |

## zoxide commands

These are commands rather than widget bindings, but they are part of the navigation model.

| Command | Action |
| --- | --- |
| `z foo` | Jump to the best-ranked learned match |
| `zi` | Open the interactive learned-jump picker |
