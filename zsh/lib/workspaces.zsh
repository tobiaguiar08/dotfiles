# Workspace registry navigation.

wsp() {
  "$HOME/.config/zsh/bin/workspace-picker" "$@"
}

wsr() {
  local result

  result=$(wsp) || return
  [[ -n "$result" ]] || return

  if [[ -d "$result" ]]; then
    builtin cd -- "$result" || return
    zle reset-prompt 2>/dev/null || true
  fi
}

if [[ -o interactive ]]; then
  workspace_palette_widget() {
    BUFFER='wsr'
    CURSOR=${#BUFFER}
    zle accept-line
  }

  zle -N workspace_palette_widget

  # Alt-o was unused in the inspected keymaps and is mnemonic for workspace.
  bindkey '^[o' workspace_palette_widget
  bindkey -M emacs '^[o' workspace_palette_widget
  bindkey -M viins '^[o' workspace_palette_widget
  bindkey -M vicmd '^[o' workspace_palette_widget
fi
