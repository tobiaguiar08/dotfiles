# Zsh workflow cheatsheet

Fast reference for the most useful commands and shortcuts in this config.

## Reload

```zsh
exec zsh
```

## Sessions

| Command / Shortcut | Action |
| --- | --- |
| `Ctrl-G` / `asp` | start or continue a session of Claude or Cline |

## tmux windows

| Key | Action |
| --- | --- |
| `Ctrl-Space` `w` | find a window on every tmux server, and go there |
| `Ctrl-Space` `W` | tree of this server, to also kill, tag or rename |

`tmux-windows` does the same from a shell outside of tmux. When leaving would
end a session, it asks: `k` keeps it, `d` lets it end, any other key stays.

## Navigation

| Command / Shortcut | Action |
| --- | --- |
| `Ctrl-T` | insert file path(s) from fzf picker |
| `Alt-C` | pick a directory and `cd` there |
| `z <query>` | zoxide jump |
| `zi` | interactive zoxide picker |
| `ll` | rich directory listing |
| `la` | rich all-files listing |
| `lt` | rich two-level tree view |

In the pickers:

| Key | Action |
| --- | --- |
| `Alt-J` / `Alt-K` | scroll the preview by a line |
| `Ctrl-F` / `Ctrl-B` | scroll the preview by a page |

## Read and page files

| Command | Use when |
| --- | --- |
| `cat file` | quick rendered file read |
| `less file` | plain pager read, with `lesspipe` when available |
| `rawcat file` | force original `cat` |
| `rawls` / `rawtree` | force original `ls` / `tree` |

## Rendering rules of thumb

- `cat file | less` is intentionally not auto-rendered
- use `less file` when you want plain `less` behavior plus any `lesspipe` preprocessing
- set `ZSH_RENDER_DISABLE_LESSPIPE=1` before loading the shell config if you want to opt out for one session
