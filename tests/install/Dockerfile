# A clean system with the programs for the shell and the tests, without the
# desktop. The oldest Python and tmux that the tools support come from this
# Ubuntu.
FROM ubuntu:24.04
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
		bat ca-certificates curl direnv eza fd-find fzf git jq procps python3 \
		python3-pytest ripgrep tmux zoxide zsh \
	&& rm -rf /var/lib/apt/lists/*
COPY .github/install-nvim /usr/local/bin/install-nvim
RUN install-nvim /usr/local
RUN useradd --create-home --shell /usr/bin/zsh tester
USER tester
ENV LANG=C.UTF-8 PATH=/home/tester/.local/bin:/usr/local/bin:/usr/bin:/bin
COPY --chown=tester . /home/tester/.config/dotfiles
WORKDIR /home/tester/.config/dotfiles
CMD ["tests/install/in-container"]
