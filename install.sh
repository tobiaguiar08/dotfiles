#!/bin/sh
# Link these dotfiles into the home directory and report missing programs.
set -eu

usage() {
	cat <<'EOF'
Usage: install.sh [--dry-run]

Links the configs in this repository into $HOME. Never replaces an existing
file: it reports the conflict, links the rest and exits with status 1.
Safe to run again.

  --dry-run   show what would change, change nothing
  -h, --help  show this help
EOF
}

dry_run=
case "${1:-}" in
'') ;;
--dry-run) dry_run=1 ;;
-h | --help)
	usage
	exit 0
	;;
*)
	usage >&2
	exit 2
	;;
esac

repo=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
changed=0
conflicts=0

# link TARGET LINK: TARGET is the text stored in the link.
link() {
	if [ -L "$2" ] && [ "$(readlink -- "$2")" = "$1" ]; then
		return
	fi
	if [ -e "$2" ] || [ -L "$2" ]; then
		printf 'conflict: %s exists, move it away and run again\n' "$2" >&2
		conflicts=$((conflicts + 1))
		return
	fi
	if [ -z "$dry_run" ]; then
		mkdir -p -- "$(dirname -- "$2")"
		ln -s -- "$1" "$2"
	fi
	printf 'link: %s -> %s\n' "$2" "$1"
	changed=$((changed + 1))
}

link "$repo/zshrc" "$HOME/.zshrc"
link "$repo/p10k.zsh" "$HOME/.p10k.zsh"
link "$repo/tmux/tmux.conf" "$HOME/.tmux.conf"
# The configs refer to each other through ~/.config, not XDG_CONFIG_HOME.
for dir in clangd dunst ghostty hypr nvim waybar zsh; do
	link "$repo/$dir" "$HOME/.config/$dir"
done

for tool in "$repo"/tools/*/*; do
	link "$tool" "$HOME/.local/bin/${tool##*/}"
done

# Settings of this PC, picked by host name.
machine=$(uname -n)
machine=${machine%%.*}
for ext in lua conf; do
	name=$machine
	[ -e "$repo/hypr/machines/$name.$ext" ] || name=default
	link "machines/$name.$ext" "$repo/hypr/machine.$ext"
done

# need GROUP PROGRAM...: a|b means either name will do.
need() {
	group=$1
	shift
	missing=
	for names in "$@"; do
		found=
		for name in $(printf '%s' "$names" | tr '|' ' '); do
			if command -v "$name" >/dev/null 2>&1; then
				found=1
			fi
		done
		[ -n "$found" ] || missing="$missing $names"
	done
	[ -z "$missing" ] || printf 'missing for %s:%s\n' "$group" "$missing"
}

need shell zsh git fzf direnv zoxide eza 'bat|batcat' 'fd|fdfind' rg jq python3
need terminal tmux nvim clangd yazi
need desktop firefox flock Hyprland waybar dunst dunstify fuzzel ghostty hypridle hyprlock wlogout \
	flameshot grim slurp wl-paste cliphist notify-send playerctl pavucontrol nc

# These are cloned, not packaged.
while read -r path url; do
	[ -e "$HOME/$path" ] || printf 'missing: ~/%s (%s)\n' "$path" "$url"
done <<'EOF'
.oh-my-zsh https://github.com/ohmyzsh/ohmyzsh
.oh-my-zsh/custom/themes/powerlevel10k https://github.com/romkatv/powerlevel10k
.oh-my-zsh/custom/plugins/zsh-autosuggestions https://github.com/zsh-users/zsh-autosuggestions
.tmux/plugins/tpm https://github.com/tmux-plugins/tpm
EOF

if command -v nvim >/dev/null 2>&1 &&
	! NVIM_LOG_FILE=/dev/null nvim --clean --headless -c 'if !has("nvim-0.12") | cquit | endif' -c quit >/dev/null 2>&1; then
	printf 'outdated: nvim, this config needs 0.12 or later\n'
fi

if [ "$conflicts" -gt 0 ]; then
	exit 1
fi
if [ "$changed" -eq 0 ]; then
	printf 'links unchanged\n'
fi
