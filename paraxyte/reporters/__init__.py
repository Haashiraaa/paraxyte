"""Importing a plug-in here is what registers it."""
from . import browser, terminal

__all__ = ["browser", "terminal"]
