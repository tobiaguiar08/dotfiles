# Rendering layer

## Goal

The rendering layer improves terminal readability while preserving fallbacks.

It enhances common commands without hard-depending on richer tools, and it keeps richer paging behind explicit helpers so ordinary pipelines stay ordinary.

## Enhanced commands

### `ls`

When available, `eza` is preferred over `exa`.

Current aliases:

- `ls`
- `ll`
- `la`
- `lt`

Intent:

- directories first
- icons when supported
- denser useful defaults for day-to-day shell work

### `cat`

The `cat` function prefers:

1. `bat`
2. `batcat`
3. plain `cat`

It uses bat only for common file-read cases.

It falls back to plain `cat` for:

- stdin
- flag-heavy invocations
- directories

`cat file | less` is intentionally not auto-rendered.

Why:

- `bat` disables color automatically when its output goes to a pipe unless color is forced
- forcing ANSI color in all `cat` pipelines would leak escape sequences into tools like `grep`, `sed`, redirects, and saved files
- `less` can render ANSI escapes with `less -R`, but that only helps if the upstream command emits ANSI in the first place

Use `vless file` when you want paged viewing with rendering.

### `less`

Plain `less` remains plain `less`.

When `lesspipe` is installed and no outer-shell `LESSOPEN` / `LESSCLOSE` is already configured, this repo enables `lesspipe` through environment variables during shell startup.

If you want to opt out for a shell session, set `ZSH_RENDER_DISABLE_LESSPIPE=1` before loading this config.

That improves ordinary `less file` reads without wrapping or replacing the `less` command itself.

This is intentionally narrower than `vless`:

- `less file` gets normal `less` behavior plus any `lesspipe` preprocessing
- `vless file` is the explicit rendered pager for bat-style ANSI output

### `vless`

The `vless` function is a rendered pager for common file-read cases.

It prefers:

1. `bat | less -R`
2. plain `less -R`

Behavior:

- forces ANSI color when piping `bat` output into `less`
- uses `less -R` so ANSI color escapes render correctly
- keeps normal `cat` pipelines untouched
- stays separate from plain `less`, which now only picks up `lesspipe` when available

It falls back to plain `less -R` for:

- stdin
- flag-heavy invocations
- directories

Use it when you want paged viewing with the same rendering style as `cat`, for example:

```zsh
vless README.md
vless lib/rendering-pager.zsh
```

### `chelp`

The `chelp` function pages command `--help` output.

It prefers:

1. `<command> --help | bat | less -R`
2. `<command> --help | less -R`

Behavior:

- requires at least one command argument
- runs the requested command with `--help`
- merges stderr into stdout so stderr-heavy help paths still page visibly
- preserves the help command's exit status instead of returning the pager status

Failure and guardrails:

- no args → usage error and exit `2`
- if the target command is missing or its help path fails, `chelp` returns that status after paging any output that was produced
- it does not try to replace `man`, shell built-in `help`, or other documentation paths

Examples:

```zsh
chelp rg
chelp git commit
chelp python -m venv
```

This keeps help paging opt-in instead of changing default command behavior globally.

### `rgp`

The `rgp` function is an explicit ripgrep-plus-pager helper.

Behavior:

- requires `rg`
- forwards ripgrep arguments unchanged except for normalizing color handling to `--color=always`
- uses `less -R` so ripgrep color survives paging
- preserves ripgrep's exit status: `0` for matches, `1` for no matches, `2` for errors
- with no args, pages `rg` help through `chelp`

Failure and guardrails:

- if `rg` is unavailable, `rgp` fails clearly instead of pretending another search tool is compatible
- valid `--color=<value>` and `--color <value>` forms are normalized to `always`
- invalid `--color` input is preserved so ripgrep still reports the original user error instead of having the wrapper silently reinterpret it
- normal `rg ... | head` or redirected output stays untouched because color forcing only happens in this explicit helper

Examples:

```zsh
rgp TODO README.md
rgp --glob '*.md' less docs
rgp --color never TODO README.md
```

### `vlog`

The `vlog` function is a lightweight log viewer with repo-owned ANSI highlighting.

Behavior:

- supports `vlog <file ...>` for file-backed viewing
- supports `command ... | vlog -` and piped stdin for streamed-in text
- highlights common severities such as `ERROR`, `WARN`, `INFO`, `DEBUG`, and `TRACE`
- handles common bare, bracketed, uppercase, and mixed-case severity forms
- dims common ISO-like timestamps and `HH:MM:SS`-style times before paging through `less -R`
- uses `command cat -- ...` for file-backed mode so it starts from raw file content instead of the repo's rendered `cat` wrapper

Failure and guardrails:

- no args with TTY stdin → usage error and exit `2`
- no args with non-TTY stdin → treat stdin as the log source and page it
- directories or unsupported flag-shaped args fall back to plain `less -R` instead of trying to reinterpret them
- if `awk` is unavailable, the highlighter falls back to plain paging instead of failing closed
- this helper is for readable snapshots, not live `tail -f` / follow-mode workflows

Examples:

```zsh
vlog /var/log/syslog
vlog build.log
printf '2026-06-28T12:34:56Z INFO boot\n2026-06-28T12:35:00Z ERROR fail\n' | vlog -
```

Like `vless` and `rgp`, `vlog` exists so richer paging stays explicit and ordinary pipelines remain clean.

### `tree`

The `tree` function prefers `eza --tree` / `exa --tree` for common invocations, including level-based browsing.

It falls back to classic `tree` for unsupported or ambiguous option patterns.

## Raw escape hatches

If you need the original commands:

- `rawls`
- `rawcat`
- `rawtree`

## Completion support

`_eza` completion is installed under:

```text
~/.local/share/zsh/site-functions/_eza
```

`pre-oh-my-zsh.zsh` ensures this directory is added to `fpath` before Oh My Zsh initializes completion.
