# Quick documentation helpers.

if [[ ! -o interactive ]]; then
  return 0
fi

zhelp() {
  local doc_path="$HOME/.config/zsh/docs/cheatsheet.md"

  if [[ ! -f "$doc_path" ]]; then
    print -u2 "Missing zsh cheatsheet: $doc_path"
    return 1
  fi

  if whence -w vless >/dev/null 2>&1; then
    vless "$doc_path"
    return
  fi

  command less -R -- "$doc_path"
}

alias zdocs='zhelp'
