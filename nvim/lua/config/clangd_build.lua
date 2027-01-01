-- Gives clangd the compile flags of the right build.
--
-- clangd uses one build, the nearest to the file. A source file that only
-- another build compiles, such as a host unit test next to firmware, gets its
-- flags from that build automatically. :ClangdBuild picks one build for all
-- files, for a file that is built for both target and host. That choice turns
-- the automatic part off and lasts until nvim exits.
local M = {}

local DB = "compile_commands.json"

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
local function project_root(path)
  local root
  for dir in vim.fs.parents(path ~= "" and path or vim.fn.getcwd() .. "/.") do
    if vim.uv.fs_stat(vim.fs.joinpath(dir, ".git")) then
      root = dir
    end
  end
  return root or vim.fn.getcwd()
end

local function find_builds(root)
  -- type = "file" skips symlinks, which would list a build twice.
  local paths = vim.fs.find(DB, { path = root, type = "file", limit = math.huge })
  table.sort(paths)
  return paths
end

-- The database clangd finds by itself: in a parent directory or its build/.
local function nearest_build(file)
  for dir in vim.fs.parents(file) do
    for _, path in ipairs({ vim.fs.joinpath(dir, DB), vim.fs.joinpath(dir, "build", DB) }) do
      if vim.uv.fs_stat(path) then
        return path
      end
    end
  end
end

local function find_entry(db, file)
  local f = io.open(db)
  if not f then
    return
  end
  local text = f:read("*a")
  f:close()
  -- Decoding is slow, so skip databases that cannot list the file.
  if not text:find(vim.fs.basename(file), 1, true) then
    return
  end
  local ok, entries = pcall(vim.json.decode, text)
  for _, entry in ipairs(ok and entries or {}) do
    local path = entry.file
    if not vim.startswith(path, "/") then
      path = vim.fs.joinpath(entry.directory, path)
    end
    if vim.fs.normalize(path) == file then
      return entry
    end
  end
end

-- Split a command line with POSIX shell quoting, without running a shell: the
-- text comes from the repository.
local function split_command(command)
  local args, arg, quote = {}, nil, nil
  local i = 1
  while i <= #command do
    local c = command:sub(i, i)
    local next_c = command:sub(i + 1, i + 1)
    if quote == "'" then
      if c == "'" then
        quote = nil
      else
        arg = arg .. c
      end
    elseif c == "\\" and (not quote or next_c:find('["\\$`]')) then
      arg = (arg or "") .. next_c
      i = i + 1
    elseif quote then
      if c == quote then
        quote = nil
      else
        arg = arg .. c
      end
    elseif c == "'" or c == '"' then
      quote = c
      arg = arg or ""
    elseif c:find("%s") then
      table.insert(args, arg)
      arg = nil
    else
      arg = (arg or "") .. c
    end
    i = i + 1
  end
  table.insert(args, arg)
  return args
end

local function has_picked_build(client)
  return vim.iter(client.config.cmd):any(function(arg)
    return vim.startswith(arg, "--compile-commands-dir=")
  end)
end

function M.on_attach(client, bufnr)
  local file = vim.fs.normalize(vim.api.nvim_buf_get_name(bufnr))
  -- Builds list source files only. clangd infers the flags of a header.
  if has_picked_build(client) or not file:find("%.c[pcx]*$") then
    return
  end
  local nearest = nearest_build(file)
  if nearest and find_entry(nearest, file) then
    return
  end
  for _, db in ipairs(find_builds(project_root(file))) do
    local entry = find_entry(db, file)
    if entry then
      client:notify("workspace/didChangeConfiguration", {
        settings = {
          compilationDatabaseChanges = {
            [file] = {
              workingDirectory = entry.directory,
              compilationCommand = entry.arguments or split_command(entry.command),
            },
          },
        },
      })
      return
    end
  end
end

function M.pick()
  local root = project_root(vim.api.nvim_buf_get_name(0))
  local choices = { { label = "automatic" } }
  for _, path in ipairs(find_builds(root)) do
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
