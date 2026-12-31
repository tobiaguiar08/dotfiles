-- Hyprland config -- keyboard-first, mouse as fallback.
-- Cheat sheet: ALT + /  (also the "?" button on the bar).
-- Reload: ALT + SHIFT + R. If this breaks, log out and pick "GNOME" at the login screen.
--
-- Read by Hyprland 0.55 and later. Ubuntu's 0.53.3 reads hyprland.conf instead, so keep
-- both in step while 0.53.3 is the fallback session.

---------- Monitors ----------
-- The USB-C dock renames connectors between boots (DP-3/DP-4 vs DP-4/DP-5),
-- so match any monitor and let Hyprland place them left to right.
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1 })
-- Samsung on the DP-to-HDMI adapter, mounted vertically. Matched by description
-- because the connector name changes. transform 1 = 90 deg, 3 = 270 deg.
local samsung = "desc:Samsung Electric Company LF24T450F SERIAL"
-- At 0x0 the other monitors line up to its right. "auto-left" gave it a negative
-- position, which makes flameshot draw its help box across two monitors.
hl.monitor({ output = samsung, mode = "preferred", position = "0x0", scale = 1, transform = 1 })

---------- Programs ----------
local terminal    = "ghostty"
local fileManager = "ghostty -e yazi"
local guiFiles    = "nautilus"
local browser     = "firefox"
local launcher    = "fuzzel"
local mod         = "ALT"
local scripts     = "~/.config/hypr/scripts/" -- expanded by the shell that runs the command

---------- Environment ----------
-- Binds run without a login shell; nvim and yazi live here.
-- hl.env does not expand variables, so build the value here. The check
-- keeps a reload from prepending the directory again.
local localBin = os.getenv("HOME") .. "/.local/bin"
local path     = os.getenv("PATH") or ""
if not (":" .. path .. ":"):find(":" .. localBin .. ":", 1, true) then
    hl.env("PATH", localBin .. ":" .. path)
end
-- Tells the scripts which hyprctl syntax this session speaks.
hl.env("HYPR_CONFIG_LANG", "lua")
hl.env("XCURSOR_SIZE", "24")
hl.env("EDITOR", "nvim")
hl.env("QT_QPA_PLATFORMTHEME", "qt6ct")
-- Java GUI tools (STM32CubeMX, IDEs) render blank in tiling compositors without this.
hl.env("_JAVA_AWT_WM_NONREPARENTING", "1")

---------- Autostart ----------
-- hyprland.start fires once per compositor start, like exec-once.
hl.on("hyprland.start", function()
    hl.exec_cmd("waybar")
    hl.exec_cmd("dunst")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")
    hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd("blueman-applet")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    hl.exec_cmd(scripts .. "workspaces.sh")
end)

---------- Input ----------
hl.config({
    input = {
        kb_layout    = "us",
        follow_mouse = 1,
        sensitivity  = 0,
        touchpad     = {
            natural_scroll = true,
        },
    },
})

---------- Look ----------
hl.config({
    general = {
        gaps_in     = 4,
        gaps_out    = 8,
        border_size = 2,
        col = {
            active_border   = "rgb(7aa2f7)",
            inactive_border = "rgb(414868)",
        },
        layout = "dwindle",
        -- Mouse fallback: drag window borders to resize.
        resize_on_border = true,
    },

    decoration = {
        rounding = 6,
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
        -- Always open new windows right/below, never based on mouse position.
        force_split = 2,
    },

    misc = {
        -- Let lock.sh start a new hyprlock after the old one died.
        allow_session_lock_restore = true,
        disable_hyprland_logo      = true,
        force_default_wallpaper    = 0,
        background_color           = "rgb(1a1b26)",
        -- Only rescue new windows that are fully off screen. Forcing them inside one
        -- monitor pushes the flameshot window, which spans all three, off to the left.
        new_float_force_onscreen   = 1,
    },
})

for _, leaf in ipairs({ "windows", "workspaces", "fade" }) do
    hl.animation({ leaf = leaf, enabled = true, speed = 3, bezier = "default" })
end

---------- Keybindings ----------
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
run(mod .. " + Return", scripts .. "tmux-menu.sh terminal")
run(mod .. " + Space", launcher)
run(mod .. " + E", fileManager)
run(mod .. " + SHIFT + E", guiFiles)
run(mod .. " + B", browser)
run(mod .. " + slash", scripts .. "keybinds-help.sh")
run(mod .. " + SHIFT + slash", terminal .. " -e nvim ~/.config/hypr/cheatsheet.md")
run(mod .. " + W", scripts .. "tmux-menu.sh")
run(mod .. " + V", [[cliphist list | fuzzel --dmenu --prompt "clipboard> " | cliphist decode | wl-copy]])
-- Keyboard equivalents of the bar modules.
run(mod .. " + SHIFT + A", "pavucontrol")
run(mod .. " + SHIFT + M", terminal .. " -e htop")
run(mod .. " + SHIFT + N", "nm-connection-editor")
run(mod .. " + SHIFT + B", "blueman-manager")
run(mod .. " + SHIFT + C", [==[notify-send Calendar "$(python3 -c 'import calendar, time; print(calendar.month(*time.localtime()[:2]))')"]==])

-- Screenshots
run("Print", "flameshot gui")
run("SHIFT + Print", [[grim -g "$(slurp)" - | wl-copy]])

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
run(mod .. " + Escape", scripts .. "lock.sh")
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

---------- Window rules ----------
-- Flameshot opens one window; stretch it over all monitors so a region can
-- be selected anywhere. From flameshot.org/docs/guide/wayland-help.
-- Anchored on the vertical Samsung, the leftmost monitor (origin 0,0).
-- Size is the layout bounding box: 1080 + 1920 + 1920 wide, 1920 tall.
-- Update it if the monitor layout changes. Capture itself uses grim
-- (useGrimAdapter in ~/.config/flameshot/flameshot.ini).
hl.window_rule({
    name  = "flameshot-multi-display-fix",
    match = { class = "flameshot" },

    animation        = "fade",
    rounding         = 0,
    border_size      = 0,
    fullscreen_state = "0 0",
    float            = true,
    pin              = true,
    monitor          = samsung,
    move             = { 0, 0 },
    size             = { 4920, 1920 },
})
