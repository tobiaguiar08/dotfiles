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

## Settings for one machine

`hypr/machines/<hostname>.lua` holds the monitor layout of one PC. A PC without
such a file uses `default.lua`. After adding one, remove `hypr/machine.lua` and
run `install.sh` again. The `.conf` files are the same for Hyprland 0.53, which
cannot read Lua.
