# lesspipe for less in interactive shells.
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

_zsh_render_lesspipe_init
