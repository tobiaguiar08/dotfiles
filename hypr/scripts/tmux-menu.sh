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

case "$choice" in
  "new session")
    name=$(printf '' | fuzzel --dmenu --prompt "name> " --lines 0 --width 30)
    [ -n "$name" ] && exec ghostty -e tmux new-session -s "$name"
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
