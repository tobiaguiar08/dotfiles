# A clean system with only the programs the tests need. The oldest Python and
# tmux that the tools support come from this Ubuntu.
FROM ubuntu:24.04
RUN apt-get update \
	&& apt-get install -y --no-install-recommends \
		ca-certificates curl git procps python3 python3-pytest tmux zsh \
	&& rm -rf /var/lib/apt/lists/*
COPY .github/install-nvim /usr/local/bin/install-nvim
RUN install-nvim /usr/local
RUN useradd --create-home --shell /usr/bin/zsh tester
USER tester
# install.sh lists this as missing: tmux.conf starts it.
RUN git clone --quiet --depth 1 https://github.com/tmux-plugins/tpm ~/.tmux/plugins/tpm
ENV LANG=C.UTF-8 PATH=/home/tester/.local/bin:/usr/local/bin:/usr/bin:/bin
COPY --chown=tester . /home/tester/.config/dotfiles
WORKDIR /home/tester/.config/dotfiles
CMD ["tests/install/in-container"]
