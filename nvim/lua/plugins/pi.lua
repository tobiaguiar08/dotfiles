return {
  {
    "pablopunk/pi.nvim",
    config = function()
      require("pi").setup({
        provider = "anthropic",
        model = "claude-sonnet-4-6",
        context = {
          diagnostics = {
            enabled = true,
          },
        },
      })
    end,
  },
}
