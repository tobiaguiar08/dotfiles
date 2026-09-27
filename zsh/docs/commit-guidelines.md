# Commit message and patch-structure guidelines

This document defines the commit-message and commit-structure baseline for `~/.config/zsh`.

It is adapted from the Linux kernel patch submission guide, especially these sections from:

- <https://www.kernel.org/doc/html/v4.16/process/submitting-patches.html>
  - `2) Describe your changes`
  - `3) Separate your changes`
  - `14) The canonical patch format`
  - `13) Using Reported-by:, Tested-by:, Reviewed-by:, Suggested-by: and Fixes:`

This repo does **not** use kernel email patch subjects like `Subject: [PATCH ...]` for normal git commits, but the underlying principles are useful and should be applied here.

## 1. Describe your changes

A commit message should explain the change in a way that still makes sense months later.

Prefer this structure:

1. **Problem** — what is wrong or awkward now?
2. **Impact** — why should a reviewer or future reader care?
3. **Approach** — what changed to address it?
4. **Trade-offs** — what got stricter, more explicit, or less flexible?

For this repo, good commit bodies often explain shell-specific behavior such as:

- broken or fragile argument forwarding
- quoting bugs
- wrapper return-status handling
- fallback-chain behavior
- tmux / fzf / widget control flow
- startup-time or subprocess reductions
- docs or workflow clarifications that change how the tools are used

### Rules

- Lead with **why the change is needed**, not just what files changed.
- Describe **user-visible or maintainer-visible impact** in concrete terms.
- If claiming an improvement, include numbers when practical and mention trade-offs.
- Keep the commit message **self-contained**; do not rely on links alone.
- Use **imperative mood** in the subject and body.

## 2. Separate your changes

Each commit should represent **one logical change**.

### Good splits

- bug fix vs refactor
- behavior change vs cleanup
- code change vs unrelated formatting churn
- shared helper extraction vs later call-site adoption
- docs-only clarification vs functional shell change

### When to keep edits together

If one logical change naturally touches multiple files, keep those edits in the same commit.

Examples:

- a shell behavior change plus the matching docs update
- a shared helper change plus the one command that must change with it
- a new feature plus the keybinding/docs needed for it to be usable

### Rules

- Keep unrelated cleanup out of behavior-fix commits.
- Make every commit reviewable and bisect-friendly.
- If commit B depends on commit A, either split them clearly or combine them if independent review is not realistic.
- Do not leave intermediate commits that break shell startup, wrappers, widgets, or documented workflows.

## 3. Canonical format, adapted for this repo

The kernel's canonical patch format is email-oriented. For this repo, adapt the same ideas to plain git commits.

### Subject line

Use a concise, descriptive, imperative subject line.

Repo history currently prefers plain subjects such as:

- `Add shell development and review guidelines`
- `Clarify shell docs and module layout`
- `Tighten pager fallback docs and vlog matching`

Optional scope prefixes are acceptable when they improve clarity, for example:

- `docs: clarify workspace control plane actions`
- `bin/project-build-picker: preserve tmux launch cwd`

### Subject rules

- Aim for about **70-75 characters or less**.
- Make the subject **specific and unique**, not just a filename or vague action.
- The subject should say both **what changed** and, when possible, hint at **why**.
- Do **not** use `[PATCH]`-style email prefixes for normal local git commits here.

### Body rules

- Leave a blank line between the subject and body.
- Put durable changelog content in the main body.
- Wrap prose sensibly for terminal readability, roughly around **72-75 columns**.
- Write for a future reader who does not remember the discussion.
- If a commit does not need a body, keep the subject unusually clear.

### Temporary notes

If preparing patches for email, review, or handoff, temporary notes can live below a `---` separator.

For normal local git commits in this repo, prefer to omit temporary process notes from the final committed message.

## 4. Optional provenance tags worth using here

Section `13) Using Reported-by:, Tested-by:, Reviewed-by:, Suggested-by: and Fixes:` is also worth adapting.

### Recommended local use

- Use `Fixes:` when a commit clearly corrects a bug introduced by an earlier commit.
- If referencing a commit in prose or in `Fixes:`, include:
  - at least the first **12 characters** of the SHA
  - the one-line commit summary
- Use `Reviewed-by:`, `Tested-by:`, or `Suggested-by:` only when true and attributable.

Example:

```text
Fixes: 123456789abc ("Preserve invalid rgp color arguments")
```

For this repo, `Fixes:` is the most useful of these tags. The others are optional and should only be used when they reflect real review, testing, or suggestion provenance.

## 5. Practical checklist

Before committing, check:

- Does the subject describe one clear logical change?
- Would a future reader understand the problem without opening the diff first?
- If the change affects behavior, does the body explain impact and approach?
- Is unrelated cleanup split out?
- If this fixes a regression, should a `Fixes:` tag be added?
- Does the commit leave the repo in a usable, bisect-friendly state?

## 6. Repo-specific interpretation

For this repo:

- prefer the existing local commit style from recent history unless there is a reason to be more structured;
- use scope prefixes only when they genuinely improve scanability;
- keep doc-only commits separate from unrelated shell behavior changes when practical;
- treat commit messages as long-lived documentation, not just transport for the diff.

## Source and scope

Primary source:

- Linux kernel documentation: <https://www.kernel.org/doc/html/v4.16/process/submitting-patches.html>

Main source headings used:

- `2) Describe your changes`
- `3) Separate your changes`
- `14) The canonical patch format`
- `13) Using Reported-by:, Tested-by:, Reviewed-by:, Suggested-by: and Fixes:`
