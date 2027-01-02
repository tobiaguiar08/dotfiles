"""The supported agents. To add one: a module here, and an entry below."""

from agent_sessions.adapters.claude import Claude
from agent_sessions.adapters.cline import Cline
from agent_sessions.session import Adapter

ADAPTERS: tuple[Adapter, ...] = (Claude(), Cline())
