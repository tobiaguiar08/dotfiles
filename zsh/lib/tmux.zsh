# tmux shell helpers.

tsp() {
  "$HOME/.config/zsh/bin/tmux-session-picker" "$@"
}

alias tsr='tsp'

if [[ -o interactive ]]; then
  tmux_session_palette_widget() {
    BUFFER='tsp'
    CURSOR=${#BUFFER}
    zle accept-line
  }

  zle -N tmux_session_palette_widget

  # Ctrl-] was unused in the inspected keymaps and avoids clashing with the
  # default Ctrl-T fzf-file-widget binding from the packaged fzf integration.
  bindkey '^]' tmux_session_palette_widget
  bindkey -M emacs '^]' tmux_session_palette_widget
  bindkey -M viins '^]' tmux_session_palette_widget
  bindkey -M vicmd '^]' tmux_session_palette_widget
fi
