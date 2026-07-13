-- compile_commands and .clangd project configuration support
-- Handles compile_commands.json and .clangd file discovery for clangd LSP

local M = {}

---Check if compile_commands.json exists in project root
---@param bufnr number
---@return string|nil path to compile_commands.json or nil
function M.find_compile_commands(bufnr)
  local bufpath = vim.api.nvim_buf_get_name(bufnr)
  if bufpath == "" then
    return nil
  end

  local current = vim.fs.dirname(bufpath)
  local max_depth = 

  while current and current ~= "/" and max_depth >  do
    local compdb_path = vim.fs.joinpath(current, "compile_commands.json")
    if vim.fn.filereadable(compdb_path) ==  then
      return compdb_path
    end

    current = vim.fs.dirname(current)
    max_depth = max_depth - 
  end

  return nil
end

---Check if .clangd config file exists in project root
---@param bufnr number
---@return string|nil path to .clangd or nil
function M.find_clangd_config(bufnr)
  local bufpath = vim.api.nvim_buf_get_name(bufnr)
  if bufpath == "" then
    return nil
  end

  local current = vim.fs.dirname(bufpath)
  local max_depth = 

  while current and current ~= "/" and max_depth >  do
    local clangd_path = vim.fs.joinpath(current, ".clangd")
    if vim.fn.filereadable(clangd_path) ==  then
      return clangd_path
    end

    current = vim.fs.dirname(current)
    max_depth = max_depth - 
  end

  return nil
end

---Get project root by searching for compile_commands.json or .clangd
---@param bufnr number
---@return string|nil project root directory
function M.find_project_root(bufnr)
  local compdb = M.find_compile_commands(bufnr)
  if compdb then
    return vim.fs.dirname(compdb)
  end

  local clangd_config = M.find_clangd_config(bufnr)
  if clangd_config then
    return vim.fs.dirname(clangd_config)
  end

  return nil
end

---Log compile_commands.json discovery (for debugging)
function M.debug_log(message)
  local log_file = os.getenv "NVIM_LSP_LOG"
  if not log_file or log_file == "" then
    return
  end

  local timestamp = os.date "%Y-%m-%d %H:%M:%S"
  local line = string.format("[%s] %s\n", timestamp, message)

  local file = io.open(log_file, "a")
  if file then
    file:write(line)
    file:close()
  end
end

return M
