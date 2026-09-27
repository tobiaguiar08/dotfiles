# fzf-based file and directory navigation widgets.

fzf_insert_files() {
  local selected joined
  local -a items quoted

  selected=$("$HOME/.config/zsh/bin/fzf-nav-picker" files) || return
  [[ -n "$selected" ]] || return

  items=(${(f)selected})
  quoted=()
  for item in "${items[@]}"; do
    quoted+=("${(q)item}")
  done
  joined="${(j: :)quoted}"

  LBUFFER+="$joined"
  zle reset-prompt
}

fzf_cd_widget() {
  local selected target

  selected=$("$HOME/.config/zsh/bin/fzf-nav-picker" dirs) || return
  [[ -n "$selected" ]] || return

  if [[ "$selected" == "." ]]; then
    target="$PWD"
  else
    target="$PWD/$selected"
  fi

  builtin cd -- "$target" || return
  zle reset-prompt
}

if [[ -o interactive ]]; then
  zle -N fzf_insert_files
  zle -N fzf_cd_widget

  bindkey '^T' fzf_insert_files
  bindkey -M emacs '^T' fzf_insert_files
  bindkey -M viins '^T' fzf_insert_files

  bindkey '^[c' fzf_cd_widget
  bindkey -M emacs '^[c' fzf_cd_widget
  bindkey -M viins '^[c' fzf_cd_widget
fi
