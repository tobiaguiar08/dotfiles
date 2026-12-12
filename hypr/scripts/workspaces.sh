#!/usr/bin/env bash
# Pin 2 workspaces per monitor, ordered left to right by x position:
# leftmost gets 1,2, next 3,4, and so on. Re-applied on every monitor
# hotplug, because the dock renames connectors and the two HKC panels share
# one description, so a static per-monitor rule cannot tell them apart.

apply() {
    n=0
    hyprctl monitors -j | jq -r 'sort_by(.x)[].name' | while read -r mon; do
        a=$((n * 2 + 1))
        b=$((n * 2 + 2))
        for ws in "$a" "$b"; do
            hyprctl keyword workspace "$ws, monitor:$mon, persistent:true" >/dev/null
            hyprctl dispatch moveworkspacetomonitor "$ws $mon" >/dev/null
        done
        hyprctl --batch "dispatch focusmonitor $mon ; dispatch workspace $a" >/dev/null
        n=$((n + 1))
    done
}

apply
sock="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"
nc -U "$sock" | while read -r line; do
    case "$line" in
        monitoradded*|monitorremoved*) sleep 1; apply ;;
    esac
done
