-- This file needs to have same structure as nvconfig.lua 
-- https://github.com/NvChad/ui/blob/v3.0/lua/nvconfig.lua
-- Please read that file to know all available options :( 

---@type ChadrcConfig
local M = {}

M.base46 = {
	theme = "onedark",

	-- hl_override = {
	-- 	Comment = { italic = true },
	-- 	["@comment"] = { italic = true },
	-- },
}

M.nvdash = {
  load_on_startup = true,
  buttons = {
    {txt = "  Find File", keys = "ff", cmd = "Telescope find_files" },
    {txt = "󰈚  Recent Files", keys = "fo", cmd = "Telescope oldfiles" },
    {txt = "󰈭  Find Word", keys = "fw", cmd = "Telescope live_grep" },
    {txt = "  Bookmarks", keys = "ma", cmd = "Telescope marks" },
    {txt = "  Themes", keys = "th", cmd = "Telescope themes" },
    {txt = "  Mappings", keys = "ch", cmd = "NvCheatsheet" },
    {txt = "  edit config", keys = "nc", cmd = "edit ~/.config/nvim/init.lua"}
  }
}
M.ui = {
  statusline = {
    theme = "vscode",

    overriden_modules = function()
      local copilot = require("utils.copilot")

      return {
        CopilotStatus = function()
          return copilot.status()
        end,
      }
    end,

    components = {
      active = {
        {
          "mode",
          "separator",
          "file",
        },

        {
          "git",
        },

        {
          "CopilotStatus",
          "lsp_msg",
          "lsp",
          "diagnostics",
          "separator",
          "cursor",
          "position",
        },
      },

      inactive = {
        {
          "file",
        },
      },
    },
  },
}
-- M.ui = {
--   statusline = {
--     theme = "vscode",
--
--     overriden_modules = function()
--       local copilot = require("utils.copilot")
--
--       return {
--         LSP_status = function()
--           return copilot.status()
--         end,
--       }
--     end,
--   },
-- }

return M
