# tmux session picker

## Purpose

The tmux session picker makes tmux act more like a session manager from the shell prompt.

It reduces the steps required to:

- create a new session
- attach to a session outside tmux
- switch sessions inside tmux
- detach the current client

## Entrypoints

- command: `tsp`
- alias: `tsr`
- shortcut: `Ctrl-]`

## Core model

The picker presents:

- a synthetic `➕ New tmux session` row
- a synthetic `⏏️ Detach current tmux client` row when already inside tmux
- all real tmux sessions

## New session behavior

The current fzf query becomes the proposed session name.

Examples:

- query `tsn` → session `tsn`
- query `my work tree` → session `my-work-tree`

If the sanitized query is empty, a timestamped fallback name is used.

## Session actions

### Outside tmux

- selecting an existing session attaches to it
- selecting the new-session row creates or attaches to that session

### Inside tmux

- selecting an existing session switches the current client to it
- selecting the new-session row creates it detached if needed, then switches to it
- selecting detach detaches the current client

## Preview

Session preview shows:

- window count
- attached status
- creation time
- window list
- attached clients
