-- clangd runs a matching compiler to ask for its system include paths. A
-- repository's compile_commands.json names that compiler, so list only
-- directories that a cloned repository cannot write to.
local query_drivers = {
  "/usr/bin/arm-none-eabi-*",
  "/usr/bin/riscv*-elf-*",
}

return {
  "neovim/nvim-lspconfig",
  opts = {
    servers = {
      clangd = {
        mason = false,
        cmd = { "clangd", "--query-driver=" .. table.concat(query_drivers, ",") },
      },
    },
  },
}
