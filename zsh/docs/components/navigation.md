# Navigation components

## Overview

Navigation is intentionally layered instead of forcing one universal picker.

### Raw recursive navigation

Used for exhaustive exploration from the current directory.

- `Ctrl-T` → file picker
- `Alt-C` → directory picker

### Learned navigation

Used for fast recency/frequency jumps across your broader environment.

- `z <query>`
- `zi`

## File picker

### Shortcut

- `Ctrl-T`

### Behavior

- recursively lists files from the current directory
- supports multi-select with `Tab`
- inserts shell-escaped selected path(s) into the current command line

### Data source

Preference order:

1. `rg --files --hidden -g !.git`
2. `fdfind --type f --hidden --exclude .git`
3. `find`

### Preview

Preference order:

1. `bat`
2. `batcat`
3. plain text via `sed` / `cat`

## Directory picker

### Shortcut

- `Alt-C`

### Behavior

- recursively lists directories from the current directory
- selecting one changes the current shell directory

### Data source

Preference order:

1. `fdfind --type d --hidden --exclude .git`
2. `find`

### Preview

Preference order:

1. `eza --tree`
2. `exa --tree`
3. `tree`

## zoxide integration

zoxide is initialized in `lib/zoxide.zsh`.

Current behavior:

- default `z` and `zi` commands are enabled
- default `pwd` hook updates the database automatically when directory changes occur

## Why both raw pickers and zoxide exist

They solve different problems:

- raw pickers are deterministic and exhaustive
- zoxide is ranked and learned

Together they reduce both discovery cost and repeat-navigation cost.
