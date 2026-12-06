-- Extra treesitter parsers on top of what LazyVim and the enabled extras install.
return {
  "nvim-treesitter/nvim-treesitter",
  opts = { ensure_installed = { "css", "scss", "latex" } },
}
