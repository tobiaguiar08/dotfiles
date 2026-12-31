#!/usr/bin/env bash
# Pin 2 workspaces per monitor, ordered left to right by x position:
# leftmost gets 1,2, next 3,4, and so on. Re-applied on every monitor
# hotplug, because the dock renames connectors and the two HKC panels share
# one description, so a static per-monitor rule cannot tell them apart.

# hyprland.lua sets HYPR_CONFIG_LANG; Hyprland 0.53 only knows the other syntax.
pin() {
    if [ "${HYPR_CONFIG_LANG:-}" = lua ]; then
        hyprctl eval "hl.workspace_rule({ workspace = '$1', monitor = '$2', persistent = true })"
        hyprctl dispatch "hl.dsp.workspace.move({ workspace = '$1', monitor = '$2' })"
    else
        hyprctl keyword workspace "$1, monitor:$2, persistent:true"
        hyprctl dispatch moveworkspacetomonitor "$1 $2"
    fi
}

show() {
    if [ "${HYPR_CONFIG_LANG:-}" = lua ]; then
        hyprctl dispatch "hl.dsp.focus({ monitor = '$2' })"
        hyprctl dispatch "hl.dsp.focus({ workspace = '$1' })"
    else
        hyprctl --batch "dispatch focusmonitor $2 ; dispatch workspace $1"
    fi
}

apply() {
    n=0
    hyprctl monitors -j | jq -r 'sort_by(.x)[].name' | while read -r mon; do
        a=$((n * 2 + 1))
        b=$((n * 2 + 2))
        for ws in "$a" "$b"; do
            pin "$ws" "$mon" >/dev/null
        done
        show "$a" "$mon" >/dev/null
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
