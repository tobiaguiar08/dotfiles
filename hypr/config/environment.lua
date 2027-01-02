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
