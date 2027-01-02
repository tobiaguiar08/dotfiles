-- The USB-C dock renames connectors between boots (DP-3/DP-4 vs DP-4/DP-5),
-- so match any monitor and let Hyprland place them left to right.
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })
-- Exceptions for one PC live in machines/<hostname>.lua, loaded last.
