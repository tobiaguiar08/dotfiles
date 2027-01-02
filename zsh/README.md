# zsh

What `~/.zshrc` loads on top of Oh My Zsh. [`docs/cheatsheet.md`](docs/cheatsheet.md)
lists the commands and keys; `zhelp` shows it in the terminal.

| Path | Content |
|---|---|
| `init.zsh` | puts `bin/` on `PATH` and loads every file in `lib/` |
| `pre-oh-my-zsh.zsh` | what must run before Oh My Zsh sets up completion |
| `lib/` | one file per feature: functions, aliases and keys |
| `bin/` | the pickers, bash programs that use fzf |

A widget that opens a full-screen program types its command and accepts the
line, since the program needs the terminal for itself.

## Rendering

`ls`, `cat` and `tree` use `eza` and `bat` if they are installed, and the plain
programs if not. `cat` and `tree` also use the plain program for flags that they
do not know. `rawls`, `rawcat` and `rawtree` always do.

`cat file | less` has no color on purpose: color codes in every pipe would end
up in `grep`, `sed` and saved files. `vless`, `chelp`, `rgp` and `vlog` page with
color. They return the status of the command, not of the pager.

`less` shows archives and other formats through `lesspipe`, unless `LESSOPEN` is
already set. `ZSH_RENDER_DISABLE_LESSPIPE=1`, set before zsh starts, turns
that off.
