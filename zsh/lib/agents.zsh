# Sessions of coding agents.

alias asp='agent-sessions'

if [[ -o interactive ]]; then
  agent_sessions_widget() {
    # As a command, because the agent needs the terminal for itself.
    BUFFER='agent-sessions'
    CURSOR=${#BUFFER}
    zle accept-line
  }

  zle -N agent_sessions_widget
  bindkey -M emacs '^G' agent_sessions_widget
  bindkey -M viins '^G' agent_sessions_widget
  bindkey -M vicmd '^G' agent_sessions_widget
fi
