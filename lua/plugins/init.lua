return {
  {
   "nvchad/ui",
    config = function()
      require "nvchad"
    end
  },

  {
    "nvchad/base46",
    lazy = true,
    build = function()
      require("base46").load_all_highlights()
    end,
  },

  {
    "stevearc/conform.nvim",
    -- event = 'BufWritePre', -- uncomment for format on save
    opts = require "configs.conform",
  },

  -- These are some examples, uncomment them if you want to see them work!
  {
    "neovim/nvim-lspconfig",
    config = function()
      require "configs.lspconfig"
    end,
  },

  {
  "mfussenegger/nvim-dap",
  },
  {
    "rcarriga/nvim-dap-ui",
    requires = {"mfussenegger/nvim-dap"},
  },
  {
    "jay-babu/mason-nvim-dap.nvim",
  },

  -- {
  -- 	"nvim-treesitter/nvim-treesitter",
  -- 	opts = {
  -- 		ensure_installed = {
  -- 			"vim", "lua", "vimdoc",
  --      "html", "css"
  -- 		},
  -- 	},
  -- },
  {
    "github/copilot.vim",
    lazy = false,
  },
  {
    "nvim-pack/nvim-spectre",
    lazy = false,
    dependencies = { "nvim-lua/plenary.nvim" },
    config = function()
      require("spectre").setup()
    end,
  },

  {
    "CopilotC-Nvim/CopilotChat.nvim",
    dependencies = {
      { "github/copilot.vim" },   -- you are using official copilot.vim
      { "nvim-lua/plenary.nvim" },
    },
    lazy = false,
    config = function()
      require("CopilotChat").setup({
        window = {
          layout = "vertical",  -- VSCode-like vertical sidebar
          width = 40,           -- adjust to your taste
          border = "single",
        },
        mappings = {
          complete = {
            insert = "<Tab>"   -- optional: tab cycles completions on chat input
          }
        },
      })
    end,
  },
}
