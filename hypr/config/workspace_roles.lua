-- The numbers live in workspaces.conf, because scripts need them too. A broken
-- file must not stop the key bindings from loading, hence the defaults.
local function readRoles()
    local roles = { browser = "5", pages = "6" }
    local seen  = {}
    local file  = io.open(os.getenv("HOME") .. "/.config/hypr/workspaces.conf")
    if file then
        for line in file:lines() do
            local role, number = line:match("^%$workspace_(%l+)%s*=%s*([1-9])%s*$")
            if role then
                roles[role], seen[role] = number, true
            end
        end
        file:close()
    end
    for role, number in pairs(roles) do
        if not seen[role] then
            hl.exec_cmd("notify-send 'workspaces.conf' 'No valid workspace_" .. role .. ", using " .. number .. "'")
        end
    end
    return roles
end
return readRoles()
