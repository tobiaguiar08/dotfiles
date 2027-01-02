# Hyprland + mouseless cheat sheet

ALT = Alt key. Bindings source of truth: `~/.config/hypr/config/keybindings.lua` (0.53.3: `hyprland.conf`).
In Hyprland, ALT+/ shows a live, searchable list of every binding.

## Getting in and out

- Log in: log out (not lock), click your name, click the gear at bottom
  right BEFORE typing the password, pick **Hyprland** (not "uwsm").
  GDM remembers the choice.
- Back to GNOME: same gear, pick **Ubuntu**.
- Stuck: ALT+SHIFT+Esc opens the logout menu (wlogout).
  Ctrl+Alt+F3 gives a text console.
- Logs if it fails: `~/.local/share/hyprland/` or `$XDG_RUNTIME_DIR/hypr/`.

## Apps

| Keys | Action |
| --- | --- |
| ALT+Enter | Terminal (Ghostty) in the focused directory, own tmux session named after it, ends with the window |
| ALT+Space | Launcher (fuzzel) |
| ALT+E | File manager, terminal (yazi) |
| ALT+SHIFT+E | File manager, GUI (Nautilus) |
| ALT+B | Firefox on its workspace (`workspaces.conf`): focus its window, or open one (Hyprland 0.53: always a new window) |
| ALT+V | Clipboard history |
| ALT+/ | Keybinding list (pick one to run it) |
| ALT+SHIFT+/ | This cheat sheet in nvim (:q to close) |
| ALT+SHIFT+A | Audio mixer (pavucontrol) |
| ALT+SHIFT+M | CPU and memory monitor (htop) |
| ALT+SHIFT+N | Network connections |
| ALT+SHIFT+B | Bluetooth manager |
| ALT+SHIFT+C | This month's calendar, as a notification |
| Print | Flameshot screenshot |
| SHIFT+Print | Region screenshot to clipboard |

## Windows

| Keys | Action |
| --- | --- |
| ALT+H/J/K/L (or arrows) | Focus left/down/up/right |
| ALT+SHIFT+H/J/K/L | Move window |
| ALT+CTRL+H/J/K/L | Resize (hold to repeat) |
| ALT+Q | Close window |
| ALT+F | Fullscreen |
| ALT+M | Maximize (keeps bar) |
| ALT+T | Toggle floating |
| ALT+S | Toggle split direction |
| ALT+P | Pseudo-tile |
| ALT+left-drag | Move window (mouse) |
| ALT+right-drag | Resize window (mouse) |

## Workspaces and monitors

| Keys | Action |
| --- | --- |
| ALT+1..9 | Go to workspace N |
| ALT+SHIFT+1..9 | Send window to workspace N |
| ALT+Tab / ALT+SHIFT+Tab | Next / previous used workspace |
| ALT+` | Show/hide scratch workspace |
| ALT+SHIFT+` | Send window to scratch |
| ALT+, / ALT+. | Focus previous / next monitor |
| ALT+SHIFT+, / ALT+SHIFT+. | Send window to previous / next monitor |

## Session

| Keys | Action |
| --- | --- |
| ALT+Esc | Lock screen |
| ALT+SHIFT+Esc | Logout / power menu |
| ALT+SHIFT+R | Reload Hyprland config |

## Directory picker (ALT+W, "browse directory")

| Keys | Action |
| --- | --- |
| h / j / k / l | Move around, as in yazi |
| Enter | New tmux session in the hovered folder (current folder if on a file) |
| . | New tmux session in the current folder |
| q | Cancel |

## yazi (ALT+E)

| Keys | Action |
| --- | --- |
| l / Right | Enter folder, open file |
| h / Left | Parent folder |
| j / k | Move down / up |
| Enter | Enter folder or open file (smart-enter plugin) |
| PgUp / PgDn | Scroll the preview (like lazygit) |
| Shift+PgUp / Shift+PgDn, Ctrl+u / Ctrl+d | Half page in the file list |
| gh | Home folder |
| z | Jump to folder (zoxide) |
| / | Search in folder |
| ~ or F1 | All yazi keys |
| q | Quit |

## Firefox with Vimium (install from addons.mozilla.org)

| Keys | Action |
| --- | --- |
| f / F | Link hints: click / open in new tab |
| j / k | Scroll down / up |
| d / u | Half page down / up |
| gg / G | Top / bottom |
| H / L | Back / forward |
| J / K | Previous / next tab |
| x / X | Close tab / reopen it |
| o | Open URL, search or bookmark |
| T | Search open tabs |
| / then n | Find on page, next match |
| Esc | Leave a text box (Vimium keys work again) |
| ? | Show all Vimium keys |
| yy | Copy page URL |
| yt | Duplicate tab |
| p / P | Open URL from clipboard here / in new tab |
| gi | Focus first text box |
| i | Insert mode (Vimium off until Esc) |

Vimium does not run on about: pages, addons.mozilla.org or PDFs inside
Firefox. There, use Firefox's own keys:

## Firefox (built in, always work)

| Keys | Action |
| --- | --- |
| Ctrl+L | Address bar |
| Ctrl+T / Ctrl+W | New tab / close tab |
| Ctrl+Shift+T | Reopen closed tab |
| Ctrl+Tab / Ctrl+Shift+Tab | Next / previous tab |
| Alt+1..8 / Alt+9 | Go to tab N / last tab |
| Alt+Left / Alt+Right | Back / forward |
| Ctrl+F, then Enter / Shift+Enter | Find, next / previous match |
| Ctrl+R / Ctrl+Shift+R | Reload / reload without cache |
| Ctrl+N / Ctrl+Shift+P | New window / private window |
| Ctrl+D | Bookmark page |
| Ctrl+H / Ctrl+B | History / bookmarks sidebar |
| Ctrl+Shift+A | Add-ons manager |
| Ctrl+ + / Ctrl+ - / Ctrl+0 | Zoom in / out / reset |
| F6 | Cycle focus: address bar and page |

## PDFs with zathura

Source: `man zathura`. Your own settings: `~/.config/zathura/zathurarc`.

### Move around

| Keys | Action |
| --- | --- |
| j / k / h / l | Scroll down / up / left / right |
| Ctrl+d / Ctrl+u | Half page down / up |
| Space / Shift+Space | Full page down / up |
| J / K (or PgDn / PgUp) | Next / previous page |
| gg / G / 123G | First / last / page 123 |
| H / L | Top / bottom of the current page |
| P | Snap to the current page |

### Find and jump

| Keys | Action |
| --- | --- |
| / or ? then Enter | Search forward / backward |
| n / N | Next / previous match |
| Tab | Table of contents (see below) |
| f, number, Enter | Follow a link (references, "see section X") |
| F | Show where a link points, without following it |
| c | Copy a link target |
| Ctrl+o / Ctrl+i | Jump back / forward (after a link, search or G) |
| m + letter | Set a mark here |
| ' + letter | Jump to that mark |

### Table of contents (after Tab)

| Keys | Action |
| --- | --- |
| j / k | Move down / up |
| l / h | Expand / collapse entry |
| L / H | Expand all / collapse all |
| Enter or Space | Jump to entry |
| Tab or Esc | Close the table of contents |

### View

| Keys | Action |
| --- | --- |
| s / a | Fit width / fit whole page |
| + / - / = | Zoom in / out / original size |
| 150= | Zoom to 150% |
| d | Two pages side by side |
| r | Rotate 90 degrees |
| Ctrl+r | Dark mode (invert colors) |
| F11 | Fullscreen |
| F5 | Presentation mode |
| R | Reload the file (after it changed on disk) |

### Your additions

| Keys | Action |
| --- | --- |
| v | Same PDF, same page, in a new window (split) |
| Mouse-select text | Copied to the normal clipboard (Ctrl+V pastes it) |

### Files

| Keys | Action |
| --- | --- |
| o | Open another file |
| q | Quit |

Two copies full screen: press v, then ALT+SHIFT+. to send the copy
to the other monitor, then s in each.
Open a PDF from yazi: ALT+E, move to the file, Enter (zathura is the
default PDF viewer).
