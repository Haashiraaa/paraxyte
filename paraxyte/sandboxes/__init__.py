"""Importing a plug-in here is what registers it."""
from . import computer, docker

__all__ = ["computer", "docker"]
