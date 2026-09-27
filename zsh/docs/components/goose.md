# Goose session picker

## Purpose

The Goose session picker reduces the cost of resuming or starting AI sessions from a plain shell prompt.

It removes the need to manually:

- remember session IDs
- inspect session history with separate commands
- type resume flags by hand

## Entrypoints

- command: `gsp`
- alias: `gsr`
- shortcut: `Ctrl-G`

## Behavior

The picker always includes:

- `➕ New Goose session`
- all known Goose sessions sorted by most recently updated time

For existing sessions, preview uses:

```bash
goose session export --session-id <id> --format markdown
```

This gives an actual chat-history preview rather than metadata only.

## Actions

### Enter

Runs:

```bash
goose session --resume --session-id <id> --history
```

or starts a new session if `➕ New Goose session` is selected.

### Ctrl-T

If launched inside tmux:

- opens the selected Goose session in a new tmux window

If launched outside tmux:

- prints an explanatory guard message

### Ctrl-V

If launched inside tmux:

- opens the selected Goose session in a tmux split

If launched outside tmux:

- prints an explanatory guard message

## Preview cache

Session previews are cached under:

```text
~/.cache/goose-session-picker/
```

This avoids repeated exports for unchanged sessions.

## tmux passthrough note

`vim-tmux-navigator` was intercepting `Ctrl-J` in tmux unless the foreground process matched its allowed regex.

`goose` was added to the navigator pattern so Goose receives raw `Ctrl-J` when focused in tmux.
