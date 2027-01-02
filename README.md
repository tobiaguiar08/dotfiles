# dotfiles

zsh, tmux, Neovim (LazyVim), clangd and a Hyprland desktop (waybar, dunst,
ghostty).

## Set up a machine

```sh
git clone https://github.com/tobiaguiar08/dotfiles ~/.config/dotfiles
~/.config/dotfiles/install.sh --dry-run
~/.config/dotfiles/install.sh
```

`install.sh` links the configs into `$HOME` and lists the programs that are
missing. It installs nothing and never replaces an existing file.

## Layout

| To change | Look in |
| --- | --- |
| Workspace of the browser or of opened pages | `hypr/workspaces.conf` |
| Key bindings, window rules, programs, look | `hypr/config/`, one file per topic |
| When a tool may take the focus | `tools/focus/`, and the pause in `hypr/hypridle.conf` |
| How pages open in the browser | `tools/browser/` |
| What agents see of nvim (`nvim-axi`) | `lib/nvim_axi/`, one file per concern |
| What agents see of Hyprland (`hypr-axi`) | `lib/hypr_axi/`, one file per concern |
| Sessions of coding agents (`agent-sessions`, `Ctrl-G`) | `lib/agent_sessions/`, one adapter per agent |
| Windows of every tmux server (`tmux-windows`) | `lib/tmux_windows/`, one file per concern |
| Output and errors of agent commands | `lib/axi/` |
| How text from outside becomes safe to print | `lib/terminal/` |
| One program | the directory with its name; zsh also has `zshrc` and `p10k.zsh` |

Every file in `tools/*/` is a command that `install.sh` links into
`~/.local/bin`. Hyprland 0.53 reads only `hypr/hyprland.conf`.

`nvim-axi` shows agents the language servers and problems of every running
nvim, by tmux window. After an edit on disk, `nvim-axi check work:3` lets that
nvim read the file again and waits for results about the new text. `hypr-axi`
shows them the monitors, windows and key bindings. `hypr-axi doctor` lists
what is wrong with the desktop and how to correct it, and `hypr-axi reload`
loads the config only if it has no errors. `focus` and `move` act on a window,
and ask first when that moves the keyboard focus. `shot` saves a picture of a
visible workspace.

`tmux-windows`, on `prefix w` in tmux, lists the windows of every tmux server in
one fzf list and moves the terminal to the one you choose, also to another
server. It leaves out a
server that has this terminal in one of its panes, since tmux would then show
itself. It does not see that through ssh.

The Python code needs 3.12; `python3 -m pytest` tests it with its own nvim,
tmux and a fake Hyprland, and `python3 -m pytest tests/axi` tests one area.

To install these dotfiles on a clean Ubuntu and run every test there:

```sh
docker build -f tests/install/Dockerfile -t dotfiles-test . && docker run --rm --init dotfiles-test
```

GitHub runs the checks of `.github/workflows/test.yml` on every push.

## Settings for one machine

`hypr/machines/<hostname>.lua` holds the monitor layout of one PC. A PC without
such a file uses `default.lua`. After adding one, remove `hypr/machine.lua` and
run `install.sh` again. The `.conf` files are the same for Hyprland 0.53, which
cannot read Lua.
