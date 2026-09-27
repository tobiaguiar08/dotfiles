# Shell development and review guidelines

This document defines the shell coding and review baseline for `~/.config/zsh`.

It is derived from the Google Shell Style Guide and adapted to this repo's structure:

- `bin/*` → standalone Bash scripts
- `lib/*.zsh`, `init.zsh`, `pre-oh-my-zsh.zsh` → sourced Zsh config files and libraries

Use the Google guide as the default baseline, but apply it with repo-aware judgment: sourced Zsh libraries are not standalone executables, interactive shell helpers should stay ergonomic, and consistency with local conventions matters.

## Core rules

### 1. Quote expansions by default

- Quote variable expansions and command substitutions by default: `"${var}"`, `"$(cmd)"`, `"$@"`
- Prefer `${var}` over `$var` except for simple special parameters such as `$1`, `$?`, and `$#`
- Use `--` before user/file arguments when the command supports it
- Do not build argument lists in one string
- In `[[ ... ]]`, leave the right-hand side unquoted only when you intentionally want pattern matching

### 2. Use function-local variables

- Declare function-scoped variables with `local`
- Use array locals for multi-argument command state: `local -a args=()`
- When command failure matters, split declaration from assignment:

```sh
local value
value="$(some_command)" || return
```

Do not hide a failing command inside `local value="$(...)"` when the exit status matters.

### 3. Use arrays for argument lists and path lists

- Store multi-argument state in arrays, not strings
- Expand arrays as `"${arr[@]}"`
- Append with `arr+=(...)`
- Do not use `eval` to re-split a flags string
- Avoid creating arrays from unquoted command output unless splitting is intentional and controlled

### 4. Prefer modern shell forms

- Use `$(...)`, never backticks
- Use `[[ ... ]]` for string/file tests
- Use `(( ... ))` for arithmetic
- Prefer `==` for string equality in `[[ ... ]]`
- Use `-n` / `-z` for non-empty / empty checks
- For `=~`, do not quote the regex right-hand side

### 5. Check return values explicitly

Prefer direct checks:

```sh
if ! some_command; then
  printf 'message\n' >&2
  return 1
fi
```

- Preserve and return meaningful non-zero statuses from wrappers
- After pipelines, check the status that actually matters
  - Bash: `PIPESTATUS`
  - Zsh: `pipestatus`
- If a helper intentionally degrades gracefully, comment the fallback behavior

### 6. Keep stdout and stderr separate

- Errors, warnings, and usage/help diagnostics go to stderr
- Machine-consumable or piped data stays on stdout
- Prefer `printf ... >&2` in Bash
- Prefer `printf ... >&2` or `print -u2 ...` in Zsh

### 7. Comment non-obvious behavior

Add concise comments for:

- tricky quoting
- fallback chains
- pattern matching subtleties
- `eval`-based shell setup emitters
- preview/rendering behavior
- tmux / fzf control-flow glue
- cross-tool integration that is hard to infer from syntax alone

Do not add noise comments for obvious one-line logic.

### 8. Keep layout predictable

- Group functions together
- Keep top-level executable flow out of the middle of function definitions
- For longer standalone scripts in `bin/*`, prefer a bottom-level `main()` and end with `main "$@"`
- Do **not** force `main()` into sourced `*.zsh` library files
- Use lower-case underscore names for non-interactive helper functions unless a shell UX alias/function intentionally wants a shorter interactive name

### 9. Make constants and exports obvious

- Use uppercase names for true constants and exported environment settings
- In standalone Bash scripts, prefer `readonly NAME=value` and `export NAME=value` where appropriate
- In sourced Zsh config, use `readonly` / `export` when a value is genuinely intended to be stable for the session
- Do not create unnecessary globals

### 10. Use ShellCheck where practical

- Run ShellCheck on `bin/*` Bash scripts when editing them
- Use it on compatible shell snippets in repo shell files when practical, while expecting some Zsh-specific false positives
- Keep suppressions narrow: `# shellcheck disable=SCxxxx`
- Add a short reason when the suppression is not obvious
- Clean lint is not enough: still review quoting, arrays, `source`, `eval`, and pipeline status handling carefully

## Repo-specific adaptations

### Sourced Zsh libraries are not standalone Bash scripts

Do not blindly apply executable-script ceremony to:

- `lib/*.zsh`
- `init.zsh`
- `pre-oh-my-zsh.zsh`
- other sourced config files

These files may intentionally contain:

- top-level aliases
- widget bindings
- shell initialization
- sourced helper setup

Judge them for clarity and safety, not for strict standalone-script structure.

### `eval` is discouraged but not categorically banned here

`eval` should remain rare, isolated, and commented.

It is acceptable when a tool intentionally emits shell code for initialization or environment setup and there is no cleaner interface.

### Preserve caller arguments exactly in wrappers

For wrappers around tools like `tmux`, `fzf`, `less`, `tree`, `cat`, `rg`, and similar CLI helpers:

- preserve caller arguments exactly unless normalization is explicitly intended
- prefer arrays when forwarding arguments
- avoid accidental word splitting or globbing

## Review checklist

When reviewing shell changes in this repo, check:

- Are variable expansions quoted unless pattern matching or arithmetic requires otherwise?
- Are function-only variables declared `local`?
- Are arrays used for argument lists instead of string concatenation?
- Are `$(...)`, `[[ ... ]]`, and `(( ... ))` used instead of fragile older forms?
- Are errors and warnings sent to stderr?
- Are return values checked, especially around wrappers, fallbacks, and pipelines?
- Do comments explain non-obvious shell behavior?
- Is `eval` justified, isolated, and commented?
- Is `main()` used only for real standalone scripts?
- Is ShellCheck cleanliness maintained where practical?

## Source and scope

Primary source:

- Google Shell Style Guide: <https://google.github.io/styleguide/shellguide.html>

Main source headings used:

- STDOUT vs STDERR
- Comments
- Variable expansion
- Quoting
- ShellCheck
- Command Substitution
- Test / `[[ ... ]]`
- Eval
- Arrays
- Constants and Environment Variable Names
- Use Local Variables
- Function Location
- `main`
- Checking Return Values
- Builtin Commands vs. External Commands
