 ARM Cross-Compilation Support in Neovim LSP

This Neovim configuration provides robust LSP support for ARM embedded projects using clangd.

 Quick Start

 . Set ARM Toolchain Path

```bash
# Set environment variable for ARM GNU toolchain
export ARMGCC_DIR="/path/to/arm-gnu-toolchain-XXX"

# Or add to your shell profile (~/.zshrc, ~/.bashrc, etc.)
export ARMGCC_DIR="$HOME/.local/opt/arm-gnu-toolchain-14.2.rel1-x86_64-arm-none-eabi"
```

 . Create .clangd in Your Project

Copy the template and customize for your target:

```bash
cd /path/to/your/project
cp ~/.config/nvim/.clangd.template .clangd
# Edit .clangd to match your ARM target and toolchain
```

 . (Optional) Create compile_commands.json

If your build system doesn't generate compile_commands.json automatically:

```bash
# For CMake projects
cmake -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON

# For other build systems, clangd will still work but may have incomplete context
```

 How It Works

 Automatic Toolchain Detection

- Environment Variable: Checks `ARMGCC_DIR` environment variable
- Common Paths: Falls back to `/usr/bin`, `~/.local/opt`, etc.
- Query Driver: Passes detected ARM gcc to clangd for cross-compiler understanding

 Project Configuration

 .clangd File

Place in your project root. Controls:
- Target triple (arm-none-eabi, arm-linux-gnueabihf, etc.)
- CPU features (mcpu, mfpu, mfloat-abi)
- Include paths and sysroot
- Preprocessor defines

 compile_commands.json

Clangd automatically searches parent directories for this file. Contains:
- Exact compiler flags used in build
- Include directories
- Preprocessor definitions
- Per-file compilation context

 Discovery Priority

Clangd uses this order:
. `.clangd` in project root (your configuration)
. `compile_commands.json` in project hierarchy
. Query driver (our ARM toolchain detection)
. Default system includes

 Configuration Examples

 Bare-Metal ARM (Cortex-M)

```yaml
CompileFlags:
  Add:
    - "-target"
    - "arm-none-eabi"
    - "-mcpu=cortex-m4"
    - "-mfloat-abi=hard"
    - "-mfpu=fpv4-sp-d16"
    - "--sysroot=${ARMGCC_DIR}/arm-none-eabi"
```

 Linux ARM (Cortex-A)

```yaml
CompileFlags:
  Add:
    - "-target"
    - "arm-linux-gnueabihf"
    - "-march=armv7-a"
    - "--sysroot=/path/to/sysroot"
```

 Zephyr RTOS

```yaml
CompileFlags:
  Add:
    - "-target"
    - "arm-zephyr-eabi"
    - "-DCONFIG_ZEPHYR=1"
    # Include Zephyr header paths
    - "-I${ZEPHYR_BASE}/include"
```

 Debugging

 Enable LSP Logging

```bash
# Set before starting Neovim
export NVIM_LSP_LOG="/tmp/nvim_lsp.log"
export NVIM_LOG_FILE="/tmp/nvim.log"
nvim
```

 Check Clangd Status

In Neovim:
```vim
:LspInfo           " Show active LSP servers
:LspLog            " View LSP log output
```

 Verify Toolchain Detection

```bash
clangd --version
clangd --query-driver="$(which arm-none-eabi-gcc)"
```

 Troubleshooting

 No completion/diagnostics appearing

. Verify `.clangd` exists in project root
. Check `ARMGCC_DIR` environment variable: `echo $ARMGCC_DIR`
. Verify ARM toolchain is installed: `arm-none-eabi-gcc --version`
. Check LSP logs: `:LspLog`

 "Error: target not found"

- Verify target triple in `.clangd` (arm-none-eabi, arm-linux-gnueabihf, etc.)
- Check sysroot path is correct
- Verify ARM toolchain has the target variant installed

 Incorrect includes/defines

. Regenerate `compile_commands.json` from your build system
. Verify `.clangd` CompileFlags.Add values
. Check for conflicting defines in CompileFlags.Remove

 Slow completion

- Disable `--clang-tidy` in lspconfig if not needed
- Reduce `--background-index` scope with `.clangd` CompilationDatabase
- Use `--pch-storage=memory` (already enabled)

 Module Reference

 compile_commands.lua

Provides helper functions:

```lua
local cc = require("configs.compile_commands")

-- Find compile_commands.json in project hierarchy
local path = cc.find_compile_commands(bufnr)

-- Find .clangd configuration file
local config = cc.find_clangd_config(bufnr)

-- Auto-detect project root
local root = cc.find_project_root(bufnr)
```

 Best Practices

 Do:
- Keep `.clangd` in project root version control
- Use `compile_commands.json` from your build system when possible
- Set `ARMGCC_DIR` in your shell profile
- Update `.clangd` when changing build targets

 Don't:
- Use absolute paths in `.clangd` (use `${ARMGCC_DIR}` instead)
- Mix conflicting compiler flags in CompileFlags
- Commit toolchain-specific absolute paths

 Further Reading

- [Clangd Configuration](https://clangd.llvm.org/config)
- [Clangd Query Driver](https://clangd.llvm.org/design/extensionsquery-driver)
- [ARM GNU Toolchain](https://developer.arm.com/Tools-and-Software/GNU-Toolchain)

---

Last Updated: --  
Configuration: `~/.config/nvim/lua/configs/lspconfig.lua`  
Template: `~/.config/nvim/.clangd.template`
