"""The picture is of the workspace that was asked for, or there is none."""

import signal
import subprocess
import time

import pytest

from hypr_axi.connection import Hyprland
from hypr_axi.desktop import read_switch_seconds
from support.command import TOOLS
from support.hyprland import Computer, Session, monitor, window, workspace

# Shows what grim was asked, in place of a picture.
GRIM = 'echo "$4 at $2 on $WAYLAND_DISPLAY in $XDG_RUNTIME_DIR" >"$5"'


@pytest.fixture(autouse=True)
def grim(computer: Computer) -> None:
    computer.program("grim", GRIM)


def pictures(computer: Computer) -> list[str]:
    return [path.name for path in computer.runtime.rglob("*.png")]


def test_picture_of_the_monitor_that_shows_it(computer: Computer, session: Session) -> None:
    session.answers["j/monitors all"] = [
        monitor("left", 0, "1", focused=True),
        monitor("right", 1920, "4", y=100, scale=1.5),
    ]
    session.answers["j/clients"] = [
        window("0x1", 1, 0),
        window("0x4", 4, 1, at=[1930, 140], size=[200, 100]),
    ]
    session.answers["j/workspaces"] = [workspace("1", "left"), workspace("4", "right")]
    image = session.path.parent / "hypr-axi-right.png"
    result = computer.axi("shot", "4", WAYLAND_DISPLAY="wayland-of-the-caller")
    assert (result.status, result.output) == (
        0,
        f"""\
image: {image}
monitor: right
workspace: "4"
windows[1]{{address,class,title,area}}:
  0x4,editor,notes,300x150+15+60
""",
    )
    assert image.read_text() == f"right at 1.5 on wayland-7 in {computer.runtime}\n"
    assert (pictures(computer), image.stat().st_mode & 0o777) == ([image.name], 0o600)


def test_workspace_with_the_focus_by_default(computer: Computer, session: Session) -> None:
    session.answers["j/monitors all"] = [
        monitor("left", 0, "1"),
        monitor("right", 1920, "4", focused=True),
    ]
    assert 'workspace: "4"\n' in computer.axi("shot").output


@pytest.mark.parametrize(
    ("asked", "message"),
    [
        ("7", "no monitor shows workspace 7"),
        ("2", "right is asleep"),
        ("3", "special:magic covers workspace 3"),
        ("4", "no monitor shows workspace 4"),
    ],
)
def test_workspace_that_cannot_be_seen(
    computer: Computer, session: Session, asked: str, message: str
) -> None:
    session.answers["j/monitors all"] = [
        monitor("left", 0, "1", focused=True),
        monitor("right", 1, "2", dpmsStatus=False),
        monitor("covered", 2, "3", specialWorkspace={"name": "special:magic"}),
        monitor("off", 3, "4", disabled=True),
    ]
    session.answers["j/workspaces"] = [workspace(key, "left") for key in "1234"]
    result = computer.axi("shot", asked)
    assert (result.status, message in result.output, pictures(computer)) == (1, True, [])


def test_special_workspace(computer: Computer, session: Session) -> None:
    magic = {"name": "special:magic"}
    session.answers["j/monitors all"] = [monitor("left", 0, "1", specialWorkspace=magic)]
    session.answers["j/workspaces"] = [workspace("special:magic", "left")]
    session.answers["j/clients"] = [window("0x1", 1, 0), window("0x2", "special:magic", 1)]
    output = computer.axi("shot", "special:magic").output
    assert ("  0x2," in output, "  0x1," in output) == (True, False)


@pytest.mark.parametrize("arguments", [("shot",), ("shot", "1")])
@pytest.mark.parametrize(
    "after",
    [
        {"j/monitors all": [monitor("left", 0, "9", focused=True)]},
        {"j/monitors all": [monitor("right", 0, "1", focused=True)]},
        {"j/locked": {"locked": True}},
    ],
)
def test_desktop_changes_during_the_capture(
    computer: Computer, session: Session, arguments: tuple[str, ...], after: dict[str, object]
) -> None:
    session.effects["j/clients"] = lambda: session.answers.update(after)
    assert (computer.axi(*arguments).status, pictures(computer)) == (1, [])


def test_locked_screen(computer: Computer, session: Session) -> None:
    session.answers["j/locked"] = {"locked": True}
    result = computer.axi("shot")
    assert (result.status, "the screen is locked" in result.output) == (1, True)


@pytest.mark.parametrize(("asked", "key"), [("3", "5"), ("5", "5"), ("4", "4")])
def test_name_that_is_the_number_of_another(
    computer: Computer, session: Session, asked: str, key: str
) -> None:
    session.answers["j/monitors all"] = [monitor("left", 0, "4"), monitor("right", 1920, "5", "3")]
    session.answers["j/workspaces"] = [
        workspace("3", "left"),
        workspace("4", "left"),
        workspace("5", "right", name="3"),
    ]
    session.answers["j/clients"] = [
        window("0x3", 3, 0, at=[1920, 0]),
        window("0x4", 4, 1),
        window("0x5", 5, 2, name="3", at=[1920, 0]),
    ]
    output = computer.axi("shot", asked).output
    assert [address for address in ("0x3", "0x4", "0x5") if f"  {address}," in output] == [
        f"0x{key}"
    ]


@pytest.mark.parametrize(
    ("change", "listed"),
    [
        ({}, True),
        ({"visible": False}, False),
        ({"at": [1079, 1919]}, True),
        ({"at": [1080, 0]}, False),
        ({"at": [0, 1920]}, False),
        ({"at": [-99, -99]}, True),
        ({"at": [-100, 0]}, False),
    ],
)
def test_only_windows_in_the_picture_of_a_rotated_monitor(
    computer: Computer, session: Session, change: dict[str, object], listed: bool
) -> None:
    session.answers["j/monitors all"] = [monitor("left", 0, "1", focused=True, transform=1)]
    session.answers["j/clients"] = [{**window("0x1", 1, 0), **change}]
    assert ("  0x1," in computer.axi("shot").output) == listed


@pytest.mark.parametrize("script", ["echo 'no such output' >&2; exit 1", "exit 0"])
def test_failed_capture(computer: Computer, session: Session, script: str) -> None:
    computer.program("grim", script)
    result = computer.axi("shot")
    assert (result.status, "cannot capture left" in result.output) == (1, True)


def test_failed_capture_keeps_no_part(computer: Computer, session: Session) -> None:
    computer.program("grim", f"{GRIM}; exit 1")
    assert (computer.axi("shot").status, pictures(computer)) == (1, [])


def test_picture_that_cannot_be_put_in_place(computer: Computer, session: Session) -> None:
    (session.path.parent / "hypr-axi-left.png").mkdir()
    result = computer.axi("shot")
    assert (result.status, "cannot save the picture" in result.output) == (1, True)


def test_stopped_command_keeps_no_part(computer: Computer, session: Session) -> None:
    computer.program("grim", f"{GRIM}; exec sleep 30")
    command = subprocess.Popen(
        [TOOLS / "hypr/hypr-axi", "shot"], env=computer.env, stdout=subprocess.DEVNULL
    )
    end = time.monotonic() + 10
    while not pictures(computer) and time.monotonic() < end:
        time.sleep(0.02)
    command.send_signal(signal.SIGTERM)
    assert (command.wait(10), pictures(computer)) == (128 + signal.SIGTERM, [])


def animation(name: str, speed: float, **changes: object) -> dict[str, object]:
    return {"name": name, "speed": speed, "overridden": True, "enabled": True, **changes}


@pytest.mark.parametrize(
    ("animations", "seconds"),
    [
        ([], 0),
        ([animation("global", 8)], 0.8),
        (
            [
                animation("global", 8),
                animation("workspaces", 0, overridden=False),
                animation("windows", 2),
            ],
            0.8,
        ),
        ([animation("global", 8), animation("workspaces", 3), animation("windows", 2)], 0.3),
        ([animation("workspaces", 3), animation("specialWorkspaceOut", 6.5)], 0.65),
        ([animation("workspaces", 9, enabled=False), animation("windows", 2)], 0.2),
    ],
)
def test_length_of_the_switch(
    session: Session, animations: list[dict[str, object]], seconds: float
) -> None:
    session.answers["j/animations"] = [animations, []]
    assert read_switch_seconds(Hyprland(session.path)) == pytest.approx(seconds)


def test_waits_for_the_switch(computer: Computer, session: Session) -> None:
    session.answers["j/animations"] = [[animation("workspaces", 10)], []]
    started = time.monotonic()
    computer.axi("shot")
    assert time.monotonic() - started > 1
