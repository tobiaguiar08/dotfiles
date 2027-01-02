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
