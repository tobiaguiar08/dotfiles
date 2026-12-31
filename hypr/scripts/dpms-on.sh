#!/bin/sh
# Turn the monitors on, in the hyprctl syntax of the running session.
set -eu

if [ "${HYPR_CONFIG_LANG:-}" = lua ]; then
	hyprctl dispatch 'hl.dsp.dpms({ action = "on" })'
else
	hyprctl dispatch dpms on
fi
