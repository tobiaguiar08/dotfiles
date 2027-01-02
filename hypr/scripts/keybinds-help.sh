#!/usr/bin/env bash
# Searchable list of every Hyprland keybinding, generated live from the running config.
# Pick a line and press Enter to run it.

# config/keybindings.lua labels each bind in its description; older configs report the dispatcher.
if [ "${HYPR_CONFIG_LANG:-}" = lua ]; then
    action='.description'
else
    action='"\(.dispatcher) \(.arg)"'
fi

list() {
    hyprctl binds -j | jq -r '
  def mods: [ (if .modmask/64|floor%2==1 then "SUPER" else empty end),
              (if .modmask/4|floor%2==1  then "CTRL"  else empty end),
              (if .modmask/8|floor%2==1  then "ALT"   else empty end),
              (if .modmask%2==1          then "SHIFT" else empty end) ] | join("+");
  .[] | select(.key != "" ) |
  "\((mods + (if mods=="" then "" else "+" end) + .key) | .[0:24] | . + (" " * (24 - length)))  \('"$action"')"'
}

run() {
    if [ "${HYPR_CONFIG_LANG:-}" = lua ]; then
        # Level 2 long brackets: labels may contain quotes and "]]".
        hyprctl eval "runBind([==[$1]==])"
    else
        read -r disp arg <<<"$1"
        hyprctl dispatch "$disp" "$arg"
    fi
}

if [ "${1:-}" = --list ]; then
    list
    exit
fi

pick=$(list | fuzzel --dmenu --prompt "keys> " --width 80 --lines 25 | awk '{ $1=""; sub(/^ +/, ""); print }')
[ -n "$pick" ] && run "$pick"
