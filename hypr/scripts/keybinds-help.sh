#!/usr/bin/env bash
# Searchable list of every Hyprland keybinding, generated live from the running config.
# Pick a line and press Enter to run it.
hyprctl binds -j | jq -r '
  def mods: [ (if .modmask/64|floor%2==1 then "SUPER" else empty end),
              (if .modmask/4|floor%2==1  then "CTRL"  else empty end),
              (if .modmask/8|floor%2==1  then "ALT"   else empty end),
              (if .modmask%2==1          then "SHIFT" else empty end) ] | join("+");
  .[] | select(.key != "" ) |
  "\((mods + (if mods=="" then "" else "+" end) + .key) | .[0:24] | . + (" " * (24 - length)))  \(.dispatcher) \(.arg)"' \
| fuzzel --dmenu --prompt "keys> " --width 80 --lines 25 \
| awk '{ $1=""; sub(/^ +/, ""); print }' \
| { read -r disp arg; [ -n "$disp" ] && hyprctl dispatch "$disp" "$arg"; }
