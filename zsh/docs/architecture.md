# Architecture

## Goal

This Zsh configuration acts as a lightweight control plane for a terminal-first development workflow.

It is optimized for:

- low-friction shell entry
- fzf-driven selection for high-value actions
- tmux-aware branching where appropriate
- fast Goose session access from the shell
- semantic workspace jumps layered on top of raw navigation and learned jumps

## Bootstrap flow

### 1. `~/.zshrc`

The legacy `~/.zshrc` remains the stable outer bootstrap.

Main responsibilities:

- load Oh My Zsh
- set base environment variables and PATH
- source `~/.config/zsh/pre-oh-my-zsh.zsh` **before** Oh My Zsh so custom completion paths are visible before `compinit`
- source `~/.config/zsh/init.zsh` near the end

### 2. `pre-oh-my-zsh.zsh`

This file is intentionally early-stage.

Current responsibility:

- prepend `~/.local/share/zsh/site-functions` to `fpath`

This is required so completions like `_eza` are discovered before Oh My Zsh initializes completion.

### 3. `init.zsh`

This is the modular entrypoint for the versioned shell system.

Current responsibilities:

- add `~/.config/zsh/bin` to PATH
- source every module in `~/.config/zsh/lib/*.zsh`

## Directory layout

```text
~/.config/zsh/
  README.md
  docs/
  init.zsh
  pre-oh-my-zsh.zsh
  workspaces.json
  bin/
    fzf-nav-picker
    goose-session-picker
    project-build-picker
    tmux-session-picker
    workspace-picker
  lib/
    docs.zsh
    fzf-nav.zsh
    goose.zsh
    nvim-workspace.zsh
    project-build.zsh
    rendering-core.zsh
    rendering-pager.zsh
    rendering.zsh
    tmux.zsh
    workspaces.zsh
    zoxide.zsh
```

## Design principles

### Modular features

Each feature family lives in its own `lib/*.zsh` module and optional `bin/*` helper.

The current rendering and docs flow is intentionally split across:

- `lib/rendering-core.zsh` for shared tool detection
- `lib/rendering-pager.zsh` for pager-oriented helpers such as `vless`, `chelp`, `rgp`, and `vlog`
- `lib/rendering.zsh` for the lighter alias / file-view wrappers such as `cat` and `tree`
- `lib/docs.zsh` for quick local documentation access such as `zhelp`

That keeps:

- bindings local to a feature
- behavior easier to reason about
- future removal or replacement low-risk

### `accept-line` for full-screen tools

Interactive widgets that open full-screen applications such as fzf or Goose are launched via `BUFFER=...; zle accept-line` rather than running inline inside the widget.

This avoids TTY and widget-context issues with interactive applications.

### Layered navigation model

Navigation is intentionally split into three types:

1. **registered workspaces** — explicit semantic destinations
2. **zoxide learned jumps** — implicit recency/frequency navigation
3. **raw recursive pickers** — exhaustive local exploration

### Graceful fallback behavior

Rendering and preview helpers prefer richer tools when available, but degrade safely to standard CLI tools.

Examples:

- `eza` → fallback `exa` → fallback `ls` / `tree`
- `bat` → fallback `batcat` → fallback `cat`

## Current workflow stack

### Session and control layer

- Goose session picker
- tmux session picker
- workspace control plane
- project-aware build picker

### Navigation layer

- recursive file picker
- recursive directory picker
- zoxide

### Rendering and docs layer

- enhanced `ls`, `ll`, `la`, `lt`
- enhanced `cat`
- plain `less` file viewing via `lesspipe` when available
- rendered paged viewing via `vless`
- paged command help via `chelp`
- paged ripgrep via `rgp`
- highlighted log paging via `vlog`
- quick local-doc access via `zhelp` / `zdocs`
- enhanced `tree`

## Why this structure exists

This config is trying to reduce terminal workflow latency by making the shell an operational launcher rather than just a command interpreter.

The shell remains simple enough to debug, but rich enough to provide:

- fast session resumption
- tmux switching
- workspace-driven branching
- project-local build launching
- preview-heavy selection
