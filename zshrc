# Load .envrc before the instant prompt, so direnv output does not break it.
(( ${+commands[direnv]} )) && emulate zsh -c "$(direnv export zsh)"

# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Path to your Oh My Zsh installation.
export ZSH="$HOME/.oh-my-zsh"

# Set name of the theme to load
ZSH_THEME="powerlevel10k/powerlevel10k"

# Oh My Zsh plugins
plugins=(
  git
  sudo
  python
  pip
  docker
  docker-compose
  extract
  colored-man-pages
  command-not-found
  zsh-autosuggestions
)

source $ZSH/oh-my-zsh.sh

# User configuration
export EDITOR="nvim"
export PATH="$HOME/.local/bin:$PATH"

# NVM (Node Version Manager)
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
[ -s "$NVM_DIR/bash_completion" ] && . "$NVM_DIR/bash_completion"

# Bash aliases (if they exist)
if [ -f "$HOME/.bash_aliases" ]; then
  . "$HOME/.bash_aliases"
fi

# Safe fzf init (Ubuntu package locations)
if [ -f /usr/share/doc/fzf/examples/completion.zsh ]; then
  source /usr/share/doc/fzf/examples/completion.zsh
fi
if [ -f /usr/share/doc/fzf/examples/key-bindings.zsh ]; then
  source /usr/share/doc/fzf/examples/key-bindings.zsh
fi

# Colored GCC warnings and errors
export GCC_COLORS='error=01;31:warning=01;35:note=01;36:caret=01;32:locus=01:quote=01'

# Every CMake project writes compile_commands.json, which clangd needs
export CMAKE_EXPORT_COMPILE_COMMANDS=ON

# Personal Zsh extensions from ~/.config/zsh
if [ -f "$HOME/.config/zsh/init.zsh" ]; then
  source "$HOME/.config/zsh/init.zsh"
fi

# Powerlevel10k customization
[[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh

(( ${+commands[direnv]} )) && emulate zsh -c "$(direnv hook zsh)"

# Lets agents run commands in shared tmux panes and get the exit code. Last,
# after the theme and the plugins. "if", so that a PC without it starts with
# exit code 0.
if [[ -r ~/projects/tmux-pair/shell/tmux-pair.zsh ]]; then
  source ~/projects/tmux-pair/shell/tmux-pair.zsh
fi
