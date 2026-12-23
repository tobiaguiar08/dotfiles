-- Keymaps are automatically loaded on the VeryLazy event
-- Defaults: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/keymaps.lua

-- env makes Snacks treat this as a terminal separate from the bottom one.
vim.keymap.set("n", "<leader>fv", function()
  Snacks.terminal.toggle(nil, {
    cwd = LazyVim.root(),
    env = { NVIM_TERM_SPLIT = "vertical" },
    win = { position = "right" },
  })
end, { desc = "Terminal Vertical Split (Root Dir)" })
