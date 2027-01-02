local programs    = require("config.programs")
local workspaceOf = require("config.workspace_roles")

-- The browser opens on its workspace however it is started. open-page moves its own window
-- to workspaceOf.pages afterwards, so pages opened by tools stay apart from browsing.
hl.window_rule({
    name      = "browser-workspace",
    match     = { class = "^(" .. programs.browser .. ".*)$" },
    workspace = workspaceOf.browser,
})
