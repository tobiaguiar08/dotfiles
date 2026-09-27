# Neovim workspace launchers

This module adds small shell helpers for entering a Neovim workspace layout that
shows editor, Goose, and shell panes together.

The layout logic lives in `~/.config/nvim`; Zsh only provides convenient launchers.

## File

```text
~/.config/zsh/lib/nvim-workspace.zsh
```

## Commands

### `vwork`

Launches Neovim and immediately runs `:WorkspaceOpen`.

Examples:

```zsh
vwork
vwork README.md
vwork lua/chadrc.lua
```

### `vzsh`

Launches Neovim and runs `:WorkspaceEditZsh`.

Current target:

```text
~/.config/zsh/init.zsh
```

This is the modular Zsh entrypoint, not the legacy outer `~/.zshrc` bootstrap.

### `vnvim`

Launches Neovim and runs `:WorkspaceEditNvim`.

Current target:

```text
~/.config/nvim/lua/chadrc.lua
```

## Why this exists

These helpers reduce the friction of opening the workspace-oriented Neovim layout
without making that layout the default for every `nvim` invocation.

This keeps the shell responsible for **launching** workflows while Neovim stays
responsible for **owning the window layout**.
