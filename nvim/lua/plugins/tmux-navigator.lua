-- Ctrl+hjkl focuses and Ctrl+Shift+hjkl moves, across Neovim splits and tmux panes.
-- The tmux half of both is in tmux.conf.

local directions = {
  h = { name = "left", command = "TmuxNavigateLeft", tmux_edge = "pane_at_left", tmux_target = "{left-of}" },
  j = { name = "down", command = "TmuxNavigateDown", tmux_edge = "pane_at_bottom", tmux_target = "{down-of}" },
  k = { name = "up", command = "TmuxNavigateUp", tmux_edge = "pane_at_top", tmux_target = "{up-of}" },
  l = { name = "right", command = "TmuxNavigateRight", tmux_edge = "pane_at_right", tmux_target = "{right-of}" },
}

-- Swap with the neighbouring split. At the edge of Neovim, move the whole tmux pane.
local function move(key)
  local direction = directions[key]
  local here = vim.api.nvim_get_current_win()
  local there = vim.fn.win_getid(vim.fn.winnr(key))

  if there ~= here then
    local buffer, view = vim.api.nvim_win_get_buf(here), vim.fn.winsaveview()
    local other_buffer = vim.api.nvim_win_get_buf(there)
    local other_view = vim.api.nvim_win_call(there, vim.fn.winsaveview)
    vim.api.nvim_win_set_buf(here, other_buffer)
    vim.fn.winrestview(other_view)
    vim.api.nvim_win_set_buf(there, buffer)
    vim.api.nvim_set_current_win(there)
    vim.fn.winrestview(view)
  elseif vim.env.TMUX then
    local swap = "swap-pane -d -t '" .. direction.tmux_target .. "'"
    local result = vim.system({ "tmux", "if-shell", "-F", "-t", vim.env.TMUX_PANE,
      "#{" .. direction.tmux_edge .. "}", "", swap .. " -s " .. vim.env.TMUX_PANE }):wait()
    if result.code ~= 0 then
      vim.notify("tmux pane move failed: " .. result.stderr, vim.log.levels.ERROR)
    end
  end
end

local keys = {}
for key, direction in pairs(directions) do
  table.insert(keys, { "<C-" .. key .. ">", "<cmd>" .. direction.command .. "<cr>", desc = "Focus " .. direction.name })
  table.insert(keys, { "<C-S-" .. key .. ">", function() move(key) end, desc = "Move " .. direction.name })
end

return {
  "christoomey/vim-tmux-navigator",
  init = function()
    vim.g.tmux_navigator_no_mappings = 1
  end,
  keys = keys,
}
