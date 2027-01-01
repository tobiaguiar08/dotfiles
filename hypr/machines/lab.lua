-- lab: three monitors on a USB-C dock. Keep in step with lab.conf.

-- Samsung on the DP-to-HDMI adapter, mounted vertically. Matched by description
-- because the connector name changes. transform 1 = 90 deg, 3 = 270 deg.
local samsung = "desc:Samsung Electric Company LF24T450F"
-- At 0x0 the other monitors line up to its right. "auto-left" gave it a negative
-- position, which makes flameshot draw its help box across two monitors.
hl.monitor({ output = samsung, mode = "preferred", position = "0x0", scale = 1, transform = 1 })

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
