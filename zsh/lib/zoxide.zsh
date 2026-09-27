# zoxide integration.

if ! command -v zoxide >/dev/null 2>&1; then
  return 0
fi

# Use zoxide's default z/zi commands and keep the default pwd hook so database
# updates remain automatic without adding extra shell ceremony.
eval "$(zoxide init zsh)"
