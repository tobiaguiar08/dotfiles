local programs    = require("config.programs")
local workspaceOf = require("config.workspace_roles")
local mod         = "ALT"

-- keybinds-help.sh shows each label and runs the picked entry through runBind,
-- because "hyprctl binds" no longer reports what a bind does.
local actions = {}
local function bind(keys, label, action, opts)
    opts = opts or {}
    opts.description = label
    actions[label] = action
    hl.bind(keys, action, opts)
end
function runBind(label)
    hl.dispatch(actions[label])
end
local function run(keys, command, opts)
    bind(keys, command, hl.dsp.exec_cmd(command), opts)
end

-- Apps
run(mod .. " + Return", programs.scripts .. "tmux-menu.sh terminal")
run(mod .. " + Space", programs.launcher)
run(mod .. " + E", programs.fileManager)
run(mod .. " + SHIFT + E", programs.guiFiles)
-- Focuses the browser window on its workspace, or opens one.
bind(mod .. " + B", programs.browser, hl.dsp.exec_cmd("open-page --workspace " .. workspaceOf.browser))
run(mod .. " + slash", programs.scripts .. "keybinds-help.sh")
run(mod .. " + SHIFT + slash", programs.terminal .. " -e nvim ~/.config/hypr/cheatsheet.md")
run(mod .. " + W", programs.scripts .. "tmux-menu.sh")
run(mod .. " + V", [[cliphist list | fuzzel --dmenu --prompt "clipboard> " | cliphist decode | wl-copy]]) -- plan-metadata-allow: program name
-- Keyboard equivalents of the bar modules.
run(mod .. " + SHIFT + A", "pavucontrol")
run(mod .. " + SHIFT + M", programs.terminal .. " -e htop")
run(mod .. " + SHIFT + N", "nm-connection-editor")
run(mod .. " + SHIFT + B", "blueman-manager")
run(mod .. " + SHIFT + C", [==[notify-send Calendar "$(python3 -c 'import calendar, time; print(calendar.month(*time.localtime()[:2]))')"]==])

-- Screenshots
run("Print", "flameshot gui")
run("SHIFT + Print", [[grim -g "$(slurp)" - | wl-copy]]) -- plan-metadata-allow: program name

-- Windows
bind(mod .. " + Q", "close window", hl.dsp.window.close())
bind(mod .. " + F", "fullscreen", hl.dsp.window.fullscreen({ mode = "fullscreen" }))
bind(mod .. " + M", "maximize", hl.dsp.window.fullscreen({ mode = "maximized" }))
bind(mod .. " + T", "toggle floating", hl.dsp.window.float({ action = "toggle" }))
bind(mod .. " + P", "toggle pseudotile", hl.dsp.window.pseudo())
bind(mod .. " + S", "toggle split", hl.dsp.layout("togglesplit"))

-- Vim keys: focus, move and resize share one table. dx/dy is the resize step.
local vimKeys = {
    { key = "H", direction = "left",  dx = -40, dy = 0 },
    { key = "L", direction = "right", dx = 40,  dy = 0 },
    { key = "K", direction = "up",    dx = 0,   dy = -40 },
    { key = "J", direction = "down",  dx = 0,   dy = 40 },
}
for _, k in ipairs(vimKeys) do
    bind(mod .. " + " .. k.key, "focus " .. k.direction, hl.dsp.focus({ direction = k.direction }))
    bind(mod .. " + SHIFT + " .. k.key, "move window " .. k.direction, hl.dsp.window.move({ direction = k.direction }))
    bind(mod .. " + CTRL + " .. k.key, "resize window " .. k.direction, hl.dsp.window.resize({ x = k.dx, y = k.dy, relative = true }), { repeating = true })
end
-- Arrow keys focus only; key names match the directions.
for _, arrow in ipairs({ "left", "right", "up", "down" }) do
    bind(mod .. " + " .. arrow, "focus " .. arrow, hl.dsp.focus({ direction = arrow }))
end

-- Workspaces 1-9
for i = 1, 9 do
    bind(mod .. " + " .. i, "workspace " .. i, hl.dsp.focus({ workspace = i }))
    bind(mod .. " + SHIFT + " .. i, "move window to workspace " .. i, hl.dsp.window.move({ workspace = i }))
end
bind(mod .. " + Tab", "next workspace", hl.dsp.focus({ workspace = "e+1" }))
bind(mod .. " + SHIFT + Tab", "previous workspace", hl.dsp.focus({ workspace = "e-1" }))
bind(mod .. " + grave", "toggle scratch workspace", hl.dsp.workspace.toggle_special("scratch"))
bind(mod .. " + SHIFT + grave", "move window to scratch", hl.dsp.window.move({ workspace = "special:scratch" }))

-- Monitors
bind(mod .. " + comma", "focus previous monitor", hl.dsp.focus({ monitor = "-1" }))
bind(mod .. " + period", "focus next monitor", hl.dsp.focus({ monitor = "+1" }))
bind(mod .. " + SHIFT + comma", "move window to previous monitor", hl.dsp.window.move({ monitor = "-1" }))
bind(mod .. " + SHIFT + period", "move window to next monitor", hl.dsp.window.move({ monitor = "+1" }))

-- Session
run(mod .. " + Escape", programs.scripts .. "lock.sh")
run(mod .. " + SHIFT + Escape", "wlogout")
run(mod .. " + SHIFT + R", "hyprctl reload")

-- Mouse fallback: ALT + left-drag moves, ALT + right-drag resizes.
bind(mod .. " + mouse:272", "drag window (mouse)", hl.dsp.window.drag(), { mouse = true })
bind(mod .. " + mouse:273", "resize window (mouse)", hl.dsp.window.resize(), { mouse = true })

-- Media / hardware keys
run("XF86AudioRaiseVolume", "wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", { locked = true, repeating = true })
run("XF86AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", { locked = true, repeating = true })
run("XF86AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", { locked = true })
run("XF86AudioPlay", "playerctl play-pause", { locked = true })
run("XF86AudioNext", "playerctl next", { locked = true })
run("XF86AudioPrev", "playerctl previous", { locked = true })
