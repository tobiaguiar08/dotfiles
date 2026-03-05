local M = {}

function M.status()
  local ok, copilot = pcall(require, "copilot.api")
  if not ok then
    return ""        -- Copilot not loaded
  end

  local status = copilot.status.data
  if not status then
    return ""
  end

  if status.status == "InProgress" then
    return ""
  end

  if status.status == "Unauthorized" then
    return ""        -- red x
  end

  if status.status == "Enabled" then
    return ""        -- green icon
  end

  return ""
end

return M

