# Shared rendering helpers for interactive shells.
# This file intentionally loads before rendering-pager.zsh and rendering.zsh.

if [[ ! -o interactive ]]; then
  return 0
fi

_zsh_render_has() {
  command -v "$1" >/dev/null 2>&1
}

_zsh_render_exa_cmd() {
  if _zsh_render_has eza; then
    printf 'eza\n'
    return 0
  fi

  if _zsh_render_has exa; then
    printf 'exa\n'
    return 0
  fi

  return 1
}

_zsh_render_bat_cmd() {
  if _zsh_render_has bat; then
    printf 'bat\n'
    return 0
  fi

  if _zsh_render_has batcat; then
    printf 'batcat\n'
    return 0
  fi

  return 1
}
