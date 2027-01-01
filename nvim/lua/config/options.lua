-- Options are automatically loaded before lazy.nvim startup
-- Defaults: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/options.lua

-- No plugins here need the legacy remote-plugin providers; disabling them
-- silences checkhealth warnings and speeds up startup.
vim.g.loaded_node_provider = 0
vim.g.loaded_perl_provider = 0
vim.g.loaded_python3_provider = 0
vim.g.loaded_ruby_provider = 0

-- C comments such as "ex: printf(...)" are parsed as modelines and fail.
vim.opt.modeline = false
