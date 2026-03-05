require "nvchad.mappings"

-- add yours here

local map = vim.keymap.set

map("n", ";", ":", { desc = "CMD enter command mode" })
map("i", "jk", "<ESC>")

-- Indent multiple times without exiting visual mode
map("v", ">", ">gv", {desc = "Ident right"})
map("v", "<", "<gv", {desc = "Ident left"})

map("n", "<leader>ld", function ()
  local current_state = vim.diagnostic.is_enabled()
  vim.diagnostic.enable(not current_state)
  if current_state then
    vim.notify("LSP Diagnostics Disabled", vim.log.levels.INFO)
  else
    vim.notify("LSP Diagnostics Enabled", vim.log.levels.INFO)
  end
end, {silent = true, noremap = true, desc = "Toggle LSP diagnostics"})
-- map({ "n", "i", "v" }, "<C-s>", "<cmd> w <cr>")

---------------------------------------------------
-- Open full Spectre panel
map("n", "<leader>s", function()
  require("spectre").open()
end, { desc = "Open Spectre (search & replace)" })

-- Search current word
map("n", "<leader>sw", function()
  require("spectre").open_visual({ select_word = true })
end, { desc = "Spectre: search word" })

-- Visual selection search
map("v", "<leader>s", function()
  require("spectre").open_visual({ select_word = true })
end, { desc = "Spectre: search selection" })

-- Increase width
map("n", "<C-Right>", "<cmd>vertical resize +3<cr>", { desc = "Increase window width" })

-- Decrease width
map("n", "<C-Left>", "<cmd>vertical resize -3<cr>", { desc = "Decrease window width" })

-- Increase height
map("n", "<C-Up>", "<cmd>resize +3<cr>", { desc = "Increase window height" })

-- Decrease height
map("n", "<C-Down>", "<cmd>resize -3<cr>", { desc = "Decrease window height" })
