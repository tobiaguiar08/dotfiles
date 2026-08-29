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
setup("neocmake", {})

-------------------------------------------------------
-- Clangd with ARM GNU cross-compilation support
-------------------------------------------------------
local function build_clangd_cmd()
  local cmd = {
    "clangd",
    "--background-index",
    "--fallback-style=Google",
    "--all-scopes-completion",
    "--clang-tidy",
    "--log=error",
    "--completion-style=detailed",
    "--pch-storage=memory",
    "--enable-config",
    "--header-insertion=never",
  }

  -- Detect ARM GNU toolchain for cross-compilation
  local query_drivers = {}

  -- Check environment variables for toolchain paths
  local armgcc_dir = os.getenv "ARMGCC_DIR"
  if armgcc_dir and armgcc_dir ~= "" and vim.fn.isdirectory(armgcc_dir) == 1 then
    table.insert(query_drivers, armgcc_dir .. "/bin/arm-none-eabi-gcc")
  end

  -- Fallback to common installation paths
  if #query_drivers == 0 then
    local common_paths = {
      vim.fn.expand "~/.local/opt/arm-gnu-toolchain/bin/arm-none-eabi-gcc",
      "/usr/bin/arm-none-eabi-gcc",
      "/opt/arm-none-eabi/bin/arm-none-eabi-gcc",
    }
    for _, path in ipairs(common_paths) do
      if vim.fn.executable(path) == 1 then
        table.insert(query_drivers, path)
        break
      end
    end
  end

  -- Add query-driver flags for toolchain detection
  if #query_drivers > 0 then
    table.insert(cmd, "--query-driver=" .. table.concat(query_drivers, ","))
  end

  return cmd
end

setup("clangd", {
  root_dir = function(bufnr, on_dir)
    local compile_commands = require "configs.compile_commands"
    local root = compile_commands.find_root_and_compdb(bufnr)
    if not root then
      root = vim.fs.root(bufnr, {
        ".clangd",
        ".clang-tidy",
        ".clang-format",
        "compile_commands.json",
        "compile_flags.txt",
        "configure.ac",
        ".git",
      })
    end
    if root then
      on_dir(root)
    end
  end,

  cmd = function(dispatchers, config)
    local compile_commands = require "configs.compile_commands"
    local argv = build_clangd_cmd()

    -- Pull any --query-driver already produced by build_clangd_cmd() (the ARM
    -- fallback) out of argv so it can be merged with compdb-derived drivers
    -- into a single flag instead of two competing ones.
    local drivers = {}
    for i = #argv, 1, -1 do
      local val = argv[i]:match "^%-%-query%-driver=(.+)$"
      if val then
        table.remove(argv, i)
        for path in val:gmatch "[^,]+" do
          drivers[path] = true
        end
      end
    end

    local compdb = config.root_dir and compile_commands.compdb_for_root(config.root_dir)
    if compdb then
      for _, path in ipairs(compile_commands.query_drivers_for(compdb, config.root_dir)) do
        drivers[path] = true
      end
    end

    local merged = vim.tbl_keys(drivers)
    table.sort(merged)
    if #merged > 0 then
      table.insert(argv, "--query-driver=" .. table.concat(merged, ","))
    end
    if compdb then
      table.insert(argv, "--compile-commands-dir=" .. vim.fs.dirname(compdb))
    end

    return vim.lsp.rpc.start(argv, dispatchers)
  end,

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

vim.lsp.enable({ "html", "cssls", "bashls", "neocmake", "clangd" })
