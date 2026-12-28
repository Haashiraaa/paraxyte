"""Importing a plug-in here is what registers it."""
from . import github, local

__all__ = ["github", "local"]
