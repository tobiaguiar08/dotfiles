"""Runs end, clean up and do not disturb each other."""

import subprocess
import time

from support.desktop import COMMAND, Desktop
from support.fake_server import has_observer, open_file, start_check

LISTENERS = 'return #vim.api.nvim_get_autocmds({ event = "LspRequest" })'


def test_observer_is_removed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.axi("check", str(pid))
    assert has_observer(desktop, pid) == "false"


def test_listener_is_removed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    before = desktop.lua(pid, LISTENERS)
    desktop.axi("check", str(pid))
    assert desktop.lua(pid, LISTENERS) == before


def test_killed_check_cleans_up_after_itself(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ silent = true }")
    check = start_check(desktop, pid, "--timeout", "2")
    check.kill()
    check.communicate()
    desktop.wait_until(lambda: has_observer(desktop, pid) == "false")


def test_second_check_waits_for_the_first(desktop: Desktop) -> None:
    # A run on an unchanged file asks the server twice, so it takes over 1 s.
    pid = open_file(desktop, "fine\n", "{ delay = 500 }")
    arguments = [str(COMMAND), "check", str(pid)]
    start = time.monotonic()
    checks = [
        subprocess.Popen(arguments, cwd=desktop.files, env=desktop.env, stdout=subprocess.DEVNULL)
        for _ in range(2)
    ]
    assert [check.wait() for check in checks] == [0, 0]
    assert time.monotonic() - start > 2


def test_run_ends_when_nothing_can_be_confirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ silent = true }")
    check = start_check(desktop, pid, "--timeout", "30")
    desktop.lua(pid, 'vim.cmd("bwipeout")')
    assert check.wait(timeout=5) == 1
