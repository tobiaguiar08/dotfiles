# Workspace control plane

## Purpose

Workspaces are explicit, named, semantic jump targets.

Unlike the raw directory picker or zoxide, they let you attach stable metadata to important development locations.

## Registry

Workspace definitions live in:

```text
~/.config/zsh/workspaces.json
```

The current schema is intentionally small.

Example:

```json
{
  "name": "zephyr-tsn-apps",
  "path": "/home/user/work/zephyr_workspace/zephyr-tsn-apps",
  "tmux_session": "zephyr-tsn-apps",
  "description": "Primary Zephyr TSN workspace",
  "tags": ["zephyr", "tsn", "embedded"]
}
```

## Entrypoints

- command: `wsp`
- launcher: `wsr`
- shortcut: `Alt-O`

## Actions

### Enter

Returns the workspace path and changes the current shell directory there.

### Ctrl-T

Uses the workspace's `tmux_session` if present, otherwise derives a session name from the workspace name.

Behavior:

- outside tmux → `tmux new-session -A -s <session> -c <path>`
- inside tmux → create detached if needed, then `switch-client`

### Ctrl-G

Starts Goose from the workspace.

Behavior:

- outside tmux → `cd` into the workspace and run `goose session`
- inside tmux → open a new tmux window in the workspace running `goose session`

## Why this is useful

The workspace control plane turns a named workspace into an operational branching point:

- jump there
- switch to its tmux session
- start Goose there

This is the beginning of a shell-level control plane rather than just path jumping.
