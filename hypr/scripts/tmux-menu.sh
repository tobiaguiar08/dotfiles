#!/usr/bin/env bash
# Small fuzzel menu for tmux session management.
choice=$(printf '%s\n' \
  "new session" \
  "attach session" \
  "kill session" \
  "rename session" \
  "list sessions" \
  | fuzzel --dmenu --prompt "tmux> " --width 30 --lines 5)

[ -n "$choice" ] || exit 0

if [ "$choice" != "new session" ] && [ -z "$(tmux list-sessions 2>/dev/null)" ]; then
  notify-send "tmux" "No sessions running"
  exit 0
fi

pick_session() {
  tmux list-sessions -F '#S' 2>/dev/null \
    | fuzzel --dmenu --prompt "$1> " --width 30 --lines 8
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
  while child=$(pgrep -P "$pid" | tail -1); [ -n "$child" ]; do pid=$child; done
  readlink "/proc/$pid/cwd" || printf '%s\n' "$HOME"
}

case "$choice" in
  "new session")
    name=$(printf '' | fuzzel --dmenu --prompt "name (empty = dir)> " --lines 0 --width 30)
    dir=$(focused_dir)
    if [ -z "$name" ]; then
      base=$(basename "$dir")
      [ "$base" != "/" ] || base=root
      name=$base
      n=2
      while tmux has-session -t "=$name" 2>/dev/null; do
        name="$base-$n"
        n=$((n + 1))
      done
    fi
    exec ghostty -e tmux new-session -s "$name" -c "$dir"
    ;;
  "attach session")
    s=$(pick_session attach)
    [ -n "$s" ] && exec ghostty -e tmux attach -t "$s"
    ;;
  "kill session")
    s=$(pick_session kill)
    [ -n "$s" ] && tmux kill-session -t "$s"
    ;;
  "rename session")
    s=$(pick_session rename)
    [ -n "$s" ] || exit 0
    n=$(printf '' | fuzzel --dmenu --prompt "new name> " --lines 0 --width 30)
    [ -n "$n" ] && tmux rename-session -t "$s" "$n"
    ;;
  "list sessions")
    exec ghostty -e sh -c 'tmux list-sessions; read -r _'
    ;;
esac
