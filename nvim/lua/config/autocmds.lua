-- Autocmds are automatically loaded on the VeryLazy event
-- Defaults: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/autocmds.lua

vim.api.nvim_create_user_command("ClangdBuild", function()
  require("config.clangd_build").pick()
end, { desc = "Choose the build clangd takes compile flags from" })

vim.api.nvim_create_autocmd("LspAttach", {
  group = vim.api.nvim_create_augroup("clangd_build", {}),
  callback = function(ev)
    local client = vim.lsp.get_client_by_id(ev.data.client_id)
    if client and client.name == "clangd" then
      require("config.clangd_build").on_attach(client, ev.buf)
    end
  end,
})
