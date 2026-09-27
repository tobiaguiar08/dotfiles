# Early Zsh bootstrap hooks that must run before Oh My Zsh initialization.
# In particular, completion paths must be visible before compinit runs.

if [[ -d "$HOME/.local/share/zsh/site-functions" ]]; then
  fpath=("$HOME/.local/share/zsh/site-functions" $fpath)
fi
