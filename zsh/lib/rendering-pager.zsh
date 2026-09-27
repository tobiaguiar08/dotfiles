# Pager helpers for interactive shells.
# This file intentionally loads after rendering-core.zsh and before rendering.zsh.

if [[ ! -o interactive ]]; then
  return 0
fi

_zsh_render_lesspipe_init() {
  _zsh_render_has less || return 0
  _zsh_render_has lesspipe || return 0

  if [[ -n "${ZSH_RENDER_DISABLE_LESSPIPE:-}" ]]; then
    return 0
  fi

  if [[ -n "${LESSOPEN:-}" || -n "${LESSCLOSE:-}" ]]; then
    return 0
  fi

  eval "$(lesspipe)"
}

_zsh_render_page_ansi() {
  command less -R "$@"
}

_zsh_render_log_highlight() {
  if ! _zsh_render_has awk; then
    command cat
    return
  fi

  awk '
    BEGIN {
      red="\033[1;31m"; yellow="\033[1;33m"; green="\033[1;32m";
      blue="\033[1;34m"; cyan="\033[1;36m"; dim="\033[2m"; reset="\033[0m";
    }
    {
      # Keep the timestamp patterns interval-free so they work on mawk and gawk.
      # Only dim HH:MM:SS-style times at line start so we do not double-highlight
      # the time portion inside already-dimmed ISO timestamps.
      gsub(/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9][T ][0-9:.+,:-Z]+/, dim "&" reset)
      gsub(/^[0-9][0-9]:[0-9][0-9]:[0-9][0-9](\.[0-9][0-9][0-9])?/, dim "&" reset)

      # Highlight severity tokens using simple non-word boundaries so plain,
      # bracketed, and line-start forms are matched without coloring obvious
      # supersets such as INFORMATION or PREWARNING.
      gsub(/(^|[^[:alnum:]_])(ERROR|Error|error|FATAL|Fatal|fatal|PANIC|Panic|panic)([^[:alnum:]_]|$)/, red "&" reset)
      gsub(/(^|[^[:alnum:]_])(WARN|Warn|warn|WARNING|Warning|warning)([^[:alnum:]_]|$)/, yellow "&" reset)
      gsub(/(^|[^[:alnum:]_])(INFO|Info|info)([^[:alnum:]_]|$)/, green "&" reset)
      gsub(/(^|[^[:alnum:]_])(DEBUG|Debug|debug)([^[:alnum:]_]|$)/, blue "&" reset)
      gsub(/(^|[^[:alnum:]_])(TRACE|Trace|trace)([^[:alnum:]_]|$)/, cyan "&" reset)
      print
    }
  '
}

_zsh_render_lesspipe_init

vless() {
  local bat_cmd arg

  bat_cmd=$(_zsh_render_bat_cmd) || {
    _zsh_render_page_ansi "$@"
    return
  }

  if (( $# == 0 )); then
    _zsh_render_page_ansi
    return
  fi

  for arg in "$@"; do
    if [[ "$arg" == '-' || "$arg" == -* || -d "$arg" ]]; then
      _zsh_render_page_ansi "$@"
      return
    fi
  done

  # Force ANSI color through less for file-backed paging without polluting normal cat pipelines.
  "$bat_cmd" --paging=never --style=plain --color=always -- "$@" | _zsh_render_page_ansi
}

chelp() {
  local bat_cmd

  (( $# > 0 )) || {
    print -u2 'Usage: chelp <command> [subcommand ...]'
    return 2
  }

  bat_cmd=$(_zsh_render_bat_cmd 2>/dev/null || true)
  if [[ -n "$bat_cmd" ]]; then
    "$@" --help 2>&1 | "$bat_cmd" --paging=never --style=plain --color=always | _zsh_render_page_ansi
  else
    "$@" --help 2>&1 | _zsh_render_page_ansi
  fi

  return "${pipestatus[1]}"
}

rgp() {
  local arg after_double_dash=0 saw_color=0 expect_color_value=0
  local -a forwarded=()

  _zsh_render_has rg || {
    print -u2 'rgp requires ripgrep (rg)'
    return 127
  }

  if (( $# == 0 )); then
    chelp rg
    return
  fi

  while (( $# > 0 )); do
    arg=$1
    shift

    if (( expect_color_value )); then
      # Preserve malformed user input so rg reports it instead of silently fixing it.
      case "$arg" in
        never|auto|always|ansi)
          forwarded+=(--color=always)
          ;;
        *)
          forwarded+=(--color "$arg")
          ;;
      esac
      saw_color=1
      expect_color_value=0
      continue
    fi

    if (( after_double_dash )); then
      forwarded+=("$arg")
      continue
    fi

    case "$arg" in
      --)
        forwarded+=(--)
        after_double_dash=1
        ;;
      --color)
        if (( $# == 0 )); then
          forwarded+=(--color)
          saw_color=1
        else
          expect_color_value=1
        fi
        ;;
      --color=never|--color=auto|--color=always|--color=ansi)
        saw_color=1
        forwarded+=(--color=always)
        ;;
      --color=*)
        saw_color=1
        forwarded+=("$arg")
        ;;
      *)
        forwarded+=("$arg")
        ;;
    esac
  done

  if (( expect_color_value )); then
    forwarded+=(--color)
    saw_color=1
  fi

  if (( ! saw_color )); then
    forwarded=(--color=always "${forwarded[@]}")
  fi

  command rg "${forwarded[@]}" | _zsh_render_page_ansi
  return "${pipestatus[1]}"
}

vlog() {
  local arg

  if (( $# == 0 )); then
    if [[ -t 0 ]]; then
      print -u2 'Usage: vlog <file ...> | command ... | vlog -'
      return 2
    fi

    _zsh_render_log_highlight | _zsh_render_page_ansi
    return "${pipestatus[1]}"
  fi

  for arg in "$@"; do
    if [[ "$arg" == -* && "$arg" != '-' || -d "$arg" ]]; then
      _zsh_render_page_ansi "$@"
      return
    fi
  done

  if (( $# == 1 )) && [[ "$1" == '-' ]]; then
    _zsh_render_log_highlight | _zsh_render_page_ansi
    return "${pipestatus[1]}"
  fi

  for arg in "$@"; do
    if [[ "$arg" == '-' ]]; then
      _zsh_render_page_ansi "$@"
      return
    fi
  done

  command cat -- "$@" | _zsh_render_log_highlight | _zsh_render_page_ansi
  return "${pipestatus[1]}"
}
