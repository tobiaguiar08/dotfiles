# Rendering helpers for interactive shells.
# Core tool detection lives in rendering-core.zsh.
# Pager-oriented helpers live in rendering-pager.zsh.

if [[ ! -o interactive ]]; then
  return 0
fi

if _zsh_render_exa_cmd >/dev/null; then
  alias ls="$(_zsh_render_exa_cmd) --group-directories-first --icons=auto"
  alias ll="$(_zsh_render_exa_cmd) -lh --git --git-repos --time-style=long-iso --group-directories-first --icons=auto"
  alias la="$(_zsh_render_exa_cmd) -lah --time-style=long-iso --group-directories-first --icons=auto"
  alias lt="$(_zsh_render_exa_cmd) --tree --level=2 --group-directories-first --icons=auto"
fi

if _zsh_render_has tree; then
  alias rawtree='command tree -C'
fi

if _zsh_render_has ls; then
  alias rawls='command ls'
fi

if _zsh_render_has cat; then
  alias rawcat='command cat'
fi

cat() {
  local bat_cmd arg

  bat_cmd=$(_zsh_render_bat_cmd) || {
    command cat "$@"
    return
  }

  if (( $# == 0 )); then
    command cat
    return
  fi

  for arg in "$@"; do
    if [[ "$arg" == '-' || "$arg" == -* || -d "$arg" ]]; then
      command cat "$@"
      return
    fi
  done

  "$bat_cmd" --paging=never --style=plain -- "$@"
}

tree() {
  local exa_cmd arg level="3"
  local -a original_args=("$@")
  local -a forwarded=()
  local -a paths=()

  exa_cmd=$(_zsh_render_exa_cmd) || {
    command tree -C "$@"
    return
  }

  while (( $# > 0 )); do
    arg=$1
    case "$arg" in
      -L|--level)
        shift
        [[ $# -gt 0 ]] || {
          command tree -C "${original_args[@]}"
          return
        }
        level=$1
        ;;
      --level=*)
        level=${arg#--level=}
        ;;
      -a|--all)
        forwarded+=(--all)
        ;;
      -A|--almost-all)
        forwarded+=(--almost-all)
        ;;
      -d|--dirsfirst|--group-directories-first)
        :
        ;;
      --icons|--icons=*)
        :
        ;;
      --)
        shift
        while (( $# > 0 )); do
          paths+=("$1")
          shift
        done
        break
        ;;
      -*)
        command tree -C "${original_args[@]}"
        return
        ;;
      *)
        paths+=("$arg")
        ;;
    esac
    shift
  done

  if [[ ! "$level" =~ '^[0-9]+$' ]]; then
    command tree -C "${original_args[@]}"
    return
  fi

  if (( ${#paths[@]} > 1 )); then
    command tree -C "${original_args[@]}"
    return
  fi

  if (( ${#paths[@]} == 0 )); then
    "$exa_cmd" --tree --level="$level" --group-directories-first --icons=auto "${forwarded[@]}"
    return
  fi

  "$exa_cmd" --tree --level="$level" --group-directories-first --icons=auto "${forwarded[@]}" -- "${paths[@]}"
}
