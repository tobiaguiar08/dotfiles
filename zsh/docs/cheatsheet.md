# Zsh workflow cheatsheet

Fast reference for the most useful commands and shortcuts in this config.

## Reload and inspect

```zsh
exec zsh
zhelp
zdocs
```

Use `zhelp` or `zdocs` to open this cheatsheet in a rendered pager. If `vless` is unavailable, they fall back to plain `less -R`.

## Sessions and workspaces

| Command / Shortcut | Action |
| --- | --- |
| `Ctrl-G` | open Goose session picker |
| `gsp` | Goose session picker |
| `Ctrl-]` | open tmux session picker |
| `tsp` | tmux session picker |
| `Alt-O` | open workspace control plane |
| `wsr` | workspace control plane launcher |
| `Alt-B` | open project-aware build picker |
| `pbp` | project-aware build picker |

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

In every picker:

| Key | Action |
| --- | --- |
| `Alt-J` / `Alt-K` | scroll the preview by a line |
| `Ctrl-F` / `Ctrl-B` | scroll the preview by a page |

## Read and page files

| Command | Use when |
| --- | --- |
| `cat file` | quick rendered file read |
| `vless file` | rendered paged read |
| `less file` | plain pager read, with `lesspipe` when available |
| `rawcat file` | force original `cat` |
| `rawls` / `rawtree` | force original `ls` / `tree` |

## Search, help, and logs

| Command | Action |
| --- | --- |
| `chelp <cmd> [subcommand ...]` | paged `--help` output |
| `rgp <rg args...>` | paged ripgrep with color preserved |
| `vlog <file...>` | highlighted log viewing |
| `command ... | vlog -` | highlight piped log text |

## Neovim workspace helpers

| Command | Action |
| --- | --- |
| `vwork [files...]` | open Neovim with workspace layout |
| `vzsh` | edit this zsh config in the workspace layout |
| `vnvim` | edit Neovim config in the workspace layout |

## Rendering rules of thumb

- `cat file | less` is intentionally not auto-rendered
- use `vless file` when you want rendered paging
- use `less file` when you want plain `less` behavior plus any `lesspipe` preprocessing
- set `ZSH_RENDER_DISABLE_LESSPIPE=1` before loading the shell config if you want to opt out for one session
- use `rgp ...` instead of forcing `rg --color=always | less -R` manually
- use `vlog ...` for build logs, UART logs, and other noisy text snapshots

## Common embedded-friendly examples

```zsh
chelp arm-none-eabi-objdump
rgp CONFIG_NET_L2 .
vlog build.log
vlog uart.log
vless lib/rendering-pager.zsh
```
