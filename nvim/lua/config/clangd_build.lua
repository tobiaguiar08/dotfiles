-- :ClangdBuild picks which build's compile_commands.json clangd uses. Needed
-- when one file is built for both target and host. Lasts until nvim exits.
local M = {}

local function use(dir)
  local cmd = vim.tbl_filter(function(arg)
    return not vim.startswith(arg, "--compile-commands-dir=")
  end, vim.lsp.config.clangd.cmd)
  if dir then
    table.insert(cmd, "--compile-commands-dir=" .. dir)
  end

  -- ":lsp restart" would reuse the old command line.
  vim.lsp.enable("clangd", false)
  vim.lsp.config("clangd", { cmd = cmd })
  vim.wait(3000, function()
    return #vim.lsp.get_clients({ name = "clangd" }) == 0
  end)
  vim.lsp.enable("clangd")
end

-- The outermost git repository. A submodule is usually built from its parent.
local function project_root()
  local root
  local path = vim.api.nvim_buf_get_name(0)
  for dir in vim.fs.parents(path ~= "" and path or vim.fn.getcwd() .. "/.") do
    if vim.uv.fs_stat(vim.fs.joinpath(dir, ".git")) then
      root = dir
    end
  end
  return root or vim.fn.getcwd()
end

function M.pick()
  local root = project_root()
  local choices = { { label = "automatic (nearest to the file)" } }
  -- type = "file" skips symlinks, which would list a build twice.
  for _, path in ipairs(vim.fs.find("compile_commands.json", { path = root, type = "file", limit = math.huge })) do
    local dir = vim.fs.dirname(path)
    table.insert(choices, { label = vim.fs.relpath(root, dir) or dir, dir = dir })
  end

  vim.ui.select(choices, {
    prompt = "clangd build",
    format_item = function(choice)
      return choice.label
    end,
  }, function(choice)
    if choice then
      use(choice.dir)
    end
  end)
end

return M
