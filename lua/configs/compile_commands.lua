-- compile_commands.json discovery and toolchain-driver extraction for clangd
-- Finds a project's (possibly out-of-tree) compile_commands.json and derives the
-- --query-driver list generically from whatever compiler it actually invokes.

local M = {}

local MAX_WALK_DEPTH = 32

---Find the best compile_commands.json directly inside `dir`.
---Checks `dir/compile_commands.json`, `dir/build/compile_commands.json`, and
---`dir/build/*/compile_commands.json`; if several match, the most recently
---modified one wins.
---@param dir string
---@return string|nil
local function best_compdb_in_dir(dir)
  local candidates = {}

  local direct = vim.fs.joinpath(dir, "compile_commands.json")
  if vim.fn.filereadable(direct) == 1 then
    table.insert(candidates, direct)
  end

  local build_direct = vim.fs.joinpath(dir, "build", "compile_commands.json")
  if vim.fn.filereadable(build_direct) == 1 then
    table.insert(candidates, build_direct)
  end

  local glob_pattern = vim.fs.joinpath(dir, "build", "*", "compile_commands.json")
  for _, path in ipairs(vim.fn.glob(glob_pattern, true, true)) do
    table.insert(candidates, path)
  end

  if #candidates == 0 then
    return nil
  end
  if #candidates == 1 then
    return candidates[1]
  end

  local best, best_sec, best_nsec = nil, -1, -1
  for _, path in ipairs(candidates) do
    local stat = vim.uv.fs_stat(path)
    if stat then
      local sec, nsec = stat.mtime.sec, stat.mtime.nsec
      if sec > best_sec or (sec == best_sec and nsec > best_nsec) then
        best, best_sec, best_nsec = path, sec, nsec
      end
    end
  end
  return best
end

---Find the project root and compile_commands.json for a buffer, walking upward
---from the buffer's directory and checking out-of-tree build layouts at each
---level (not just a direct ancestor check, since compile_commands.json is
---commonly a sibling of the source tree rather than an ancestor of it).
---Gives up after MAX_WALK_DEPTH levels: a directory more than that many levels
---below the project root falls through to the vim.fs.root fallback instead.
---@param bufnr number
---@return string|nil root_dir
---@return string|nil compdb_path
function M.find_root_and_compdb(bufnr)
  local bufname = vim.api.nvim_buf_get_name(bufnr)
  if bufname == "" then
    return nil, nil
  end

  local dir = vim.fs.dirname(bufname)
  local depth = 0
  while dir and depth < MAX_WALK_DEPTH do
    local compdb = best_compdb_in_dir(dir)
    if compdb then
      return dir, compdb
    end
    local parent = vim.fs.dirname(dir)
    if parent == dir then
      break
    end
    dir = parent
    depth = depth + 1
  end

  return nil, nil
end

---Pure, single-level lookup of compile_commands.json for an already-known root.
---Does not depend on M.find_root_and_compdb having been called first.
---@param root_dir string
---@return string|nil
function M.compdb_for_root(root_dir)
  return best_compdb_in_dir(root_dir)
end

---Resolve a compile-command driver token to a canonical absolute real path.
---@param tok string|nil
---@param entry_dir string|nil
---@return string|nil
local function resolve_driver(tok, entry_dir)
  if tok == nil or tok == "" then
    return nil
  end

  local abs = tok
  if not vim.startswith(tok, "/") then
    local via_path = vim.fn.exepath(tok)
    abs = (via_path ~= "" and via_path) or vim.fs.joinpath(entry_dir or "", tok)
  end

  return vim.uv.fs_realpath(abs)
end

---Extract the unique, trusted compiler driver paths a compile_commands.json
---actually invokes, for use as clangd's --query-driver value.
---
---A resolved candidate is trusted only if it is executable AND it is not the
---same as, or a descendant of, root_dir. --query-driver causes clangd to
---execute every trusted path to harvest system include/macro info, so this
---filter exists to stop a cloned repo's own (possibly untrusted) compile_commands.json
---from pointing at an in-tree script and getting it executed. Real toolchains
---live outside the project root, so this passes normal usage. It does not
---defend against a malicious binary already installed system-wide.
---@param compdb_path string
---@param root_dir string
---@return string[]
function M.query_drivers_for(compdb_path, root_dir)
  local ok, content = pcall(function()
    local f = assert(io.open(compdb_path, "r"))
    local data = f:read("*a")
    f:close()
    return data
  end)
  if not ok then
    return {}
  end

  local decode_ok, entries = pcall(vim.json.decode, content)
  if not decode_ok or type(entries) ~= "table" then
    return {}
  end

  local real_root = vim.uv.fs_realpath(root_dir)

  local drivers = {}
  for _, entry in ipairs(entries) do
    local tok
    if type(entry.command) == "string" then
      tok = entry.command:match("^(%S+)")
    elseif type(entry.arguments) == "table" then
      tok = entry.arguments[1]
    end

    local resolved = resolve_driver(tok, entry.directory)
    if resolved and vim.fn.executable(resolved) == 1 then
      local is_in_root = real_root
        and (resolved == real_root or vim.startswith(resolved, real_root .. "/"))
      if not is_in_root then
        drivers[resolved] = true
      end
    end
  end

  local result = vim.tbl_keys(drivers)
  table.sort(result)
  return result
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
