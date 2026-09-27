# Versioned personal Zsh extensions.
# Keep ~/.zshrc as the stable bootstrap; grow features here.

if [[ -d "$HOME/.config/zsh/bin" ]]; then
  export PATH="$HOME/.config/zsh/bin:$PATH"
fi

for zsh_file in "$HOME"/.config/zsh/lib/*.zsh(N); do
  source "$zsh_file"
done
