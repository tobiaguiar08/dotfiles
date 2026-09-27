# Goose shell helpers.

# Launch the Goose session picker / launcher.
gsp() {
  "$HOME/.config/zsh/bin/goose-session-picker" "$@"
}

# Alias form for people who think in "Goose Session Picker".
alias gsr='gsp'

# Interactive widget for near-zero-latency Goose entry from a fresh shell.
if [[ -o interactive ]]; then
  goose_session_palette_widget() {
    # Launch through accept-line so Goose owns the terminal as a normal command
    # instead of being run inside the active ZLE widget context.
    BUFFER='gsp'
    CURSOR=${#BUFFER}
    zle accept-line
  }

  zle -N goose_session_palette_widget

  # Bind in the common keymaps explicitly so the shortcut survives shells that
  # start in vi insert mode instead of the default emacs map.
  bindkey '^G' goose_session_palette_widget
  bindkey -M emacs '^G' goose_session_palette_widget
  bindkey -M viins '^G' goose_session_palette_widget
  bindkey -M vicmd '^G' goose_session_palette_widget
fi
