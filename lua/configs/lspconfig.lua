-- load NVChad defaults (lua-lsp etc.)
require("nvchad.configs.lspconfig").defaults()

local nvlsp = require "nvchad.configs.lspconfig"

local default_cap = nvlsp.capabilities
local default_attach = nvlsp.on_attach
local default_init = nvlsp.on_init

local function setup(server, opts)
  opts = opts or {}
  opts.capabilities = opts.capabilities or default_cap
  opts.on_attach = opts.on_attach or default_attach
  opts.on_init = opts.on_init or default_init

  vim.lsp.config[server] = opts
end

-------------------------------------------------------
-- Standard servers
-------------------------------------------------------
setup("html")
setup("cssls")
setup("bashls")

-- CMake
setup("neocmakelsp", {})

-------------------------------------------------------
-- Clangd replacement
-------------------------------------------------------
setup("clangd", {
  cmd = {
    "clangd",
    "--background-index",
    "--fallback-style=Google",
    "--all-scopes-completion",
    "--clang-tidy",
    "--suggest-missing-includes",
    "--cross-file-rename",
    "--completion-style=detailed",
    "--pch-storage=memory",
    "--folding-ranges",
    "--enable-config",
    "--offset-encoding=utf-16",
  },

  on_attach = function(client, bufnr)
    default_attach(client, bufnr)

    local opts = { buffer = bufnr, silent = true, noremap = true }
    vim.keymap.set("n", "<leader>lh", "<cmd>ClangdSwitchSourceHeader<cr>", opts)
    vim.keymap.set("x", "<leader>lA", "<cmd>ClangdAST<cr>", opts)
    vim.keymap.set("n", "<leader>lH", "<cmd>ClangdTypeHierarchy<cr>", opts)
    vim.keymap.set("n", "<leader>lt", "<cmd>ClangdSymbolInfo<cr>", opts)
    vim.keymap.set("n", "<leader>lm", "<cmd>ClangdMemoryUsage<cr>", opts)
  end,
})
