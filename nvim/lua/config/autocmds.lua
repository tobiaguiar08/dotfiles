-- Autocmds are automatically loaded on the VeryLazy event
-- Defaults: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/autocmds.lua

vim.api.nvim_create_user_command("ClangdBuild", function()
  require("config.clangd_build").pick()
end, { desc = "Choose the build clangd takes compile flags from" })
