"""The job kinds the worker runs, each a thin handler over `core`."""
from core.jobs import Handler

HANDLERS: dict[str, Handler] = {}
