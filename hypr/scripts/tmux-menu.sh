#!/usr/bin/env bash
# Small fuzzel menu for tmux session management.
# "tmux-menu.sh terminal" opens a terminal in a session that ends with it.
# "tmux-menu.sh browse DIR" picks a folder in yazi, then starts a session there.

# Pick a session; entries show window count and attached state.
pick_session() {
  tmux list-sessions -F '#S  [#{session_windows}w#{?session_attached, attached,}]' 2>/dev/null \
    | fuzzel --dmenu --prompt "$1> " --width 40 --lines 8 \
    | sed 's/  \[[^]]*\]$//'
}

attach_session() { exec ghostty -e tmux attach -t "$1"; }
kill_session() { tmux kill-session -t "$1"; }
rename_session() {
  n=$(printf '' | fuzzel --dmenu --prompt "new name> " --lines 0 --width 30)
  [ -n "$n" ] && tmux rename-session -t "$1" "$n"
}

# Directory of the focused terminal: cwd of the deepest process under it.
# Falls back to $HOME when the focused window is not a terminal.
focused_dir() {
  win=$(hyprctl activewindow -j)
  pid=$(printf '%s' "$win" | jq -r .pid)
  case "$(printf '%s' "$win" | jq -r .class)" in
    *ghostty*) ;;
    *) printf '%s\n' "$HOME"; return ;;
  esac
  # A tmux client's own cwd is stale: ask tmux for the pane it shows.
  path=$(tmux list-clients -F '#{client_pid} #{pane_current_path}' 2>/dev/null \
    | sed -n "s/^$(pgrep -P "$pid" -x 'tmux: client' | head -1) //p")
  [ -z "$path" ] || { printf '%s\n' "$path"; return; }
  while child=$(pgrep -P "$pid" | tail -1); [ -n "$child" ]; do pid=$child; done
  readlink "/proc/$pid/cwd" || printf '%s\n' "$HOME"
}

# Session name from a directory, suffixed until unused.
free_name() {
  base=$(basename "$1" | sed 's/^\.//' | tr '.:' '__')
  [ "$base" != "/" ] || base=root
  name=$base
  n=2
  while tmux has-session -t "=$name" 2>/dev/null; do
    name="$base-$n"
    n=$((n + 1))
  done
  printf '%s\n' "$name"
}

if [ "${1:-}" = "terminal" ]; then
  dir=$(focused_dir)
  exec ghostty -e tmux new-session -s "$(free_name "$dir")" -c "$dir" \
    ';' set-option destroy-unattached on
fi

# Runs inside the terminal: the same window becomes the tmux client.
if [ "${1:-}" = "browse" ]; then
  PATH="$HOME/.local/bin:$PATH" # yazi and ya; Hyprland's PATH lacks it
  PICK_FILE=$(mktemp) || exit 1
  export PICK_FILE
  YAZI_CONFIG_HOME="$HOME/.config/hypr/yazi-picker" yazi "$2"
  dir=$(cat "$PICK_FILE")
  rm -f "$PICK_FILE"
  [ -n "$dir" ] || exit 0
  unset PICK_FILE
  exec tmux new-session -s "$(free_name "$dir")" -c "$dir"
fi

choice=$(printf '%s\n' \
  "new session" \
  "browse directory" \
  "attach session" \
  "kill session" \
  "rename session" \
  "list sessions" \
  | fuzzel --dmenu --prompt "tmux> " --width 30 --lines 6)

[ -n "$choice" ] || exit 0

if [ "$choice" != "new session" ] && [ "$choice" != "browse directory" ] && [ -z "$(tmux list-sessions 2>/dev/null)" ]; then
  notify-send "tmux" "No sessions running"
  exit 0
fi

case "$choice" in
  "new session")
    name=$(printf '' | fuzzel --dmenu --prompt "name (empty = dir)> " --lines 0 --width 30)
    dir=$(focused_dir)
    [ -n "$name" ] || name=$(free_name "$dir")
    exec ghostty -e tmux new-session -s "$name" -c "$dir"
    ;;
  "browse directory")
    exec ghostty -e "$HOME/.config/hypr/scripts/tmux-menu.sh" browse "$(focused_dir)"
    ;;
  "attach session")
    s=$(pick_session attach)
    [ -n "$s" ] && attach_session "$s"
    ;;
  "kill session")
    s=$(pick_session kill)
    [ -n "$s" ] && kill_session "$s"
    ;;
  "rename session")
    s=$(pick_session rename)
    [ -n "$s" ] && rename_session "$s"
    ;;
  "list sessions")
    s=$(pick_session sessions)
    [ -n "$s" ] || exit 0
    action=$(printf '%s\n' attach rename kill \
      | fuzzel --dmenu --prompt "$s> " --width 30 --lines 3)
    case "$action" in
      attach) attach_session "$s" ;;
      rename) rename_session "$s" ;;
      kill) kill_session "$s" ;;
    esac
    ;;
esac
