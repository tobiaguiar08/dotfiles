-- Hyprland config -- keyboard-first, mouse as fallback.
-- Cheat sheet: ALT + /  (also the "?" button on the bar).
-- Reload: ALT + SHIFT + R. If this breaks, log out and pick "GNOME" at the login screen.
--
-- Read by Hyprland 0.55 and later. Ubuntu's 0.53.3 reads hyprland.conf instead, so keep
-- both in step while 0.53.3 is the fallback session.

require("config.monitors")    -- default for every monitor
require("config.environment") -- variables for everything started from here
require("config.autostart")   -- bar, notifications, idle, tray
require("config.input")       -- keyboard, mouse, touchpad
require("config.appearance")  -- gaps, colours, animations, layout
require("config.rules")       -- which window opens where
require("config.keybindings")
-- Used by the files above:
--   config/programs.lua         browser, terminal, launcher, file manager, script folder
--   config/workspace_roles.lua  reads the numbers in workspaces.conf

-- This PC. machine.lua is a link that install.sh points at machines/<hostname>.lua,
-- or at machines/default.lua when this PC has no file of its own.
require("machine")
