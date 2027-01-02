"""The language server of each file."""

from support.desktop import START_CLIENT, Desktop


def test_lsp_shows_client_and_root(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, START_CLIENT)
    assert desktop.axi("lsp").output == (
        "count: 1 of 1 open files have a language server\n"
        "files[1]{target,file,filetype,clients}:\n"
        f'  "{pid}",a.c,c,fake\n'
        "clients[1]{target,client,root}:\n"
        f'  "{pid}",fake,/work\n'
    )
