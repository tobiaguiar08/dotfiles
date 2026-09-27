# Neovim workspace launch helpers.

vwork() {
  command nvim "$@" '+WorkspaceOpen'
}

vzsh() {
  command nvim '+WorkspaceEditZsh'
}

vnvim() {
  command nvim '+WorkspaceEditNvim'
}
