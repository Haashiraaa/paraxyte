"""Importing a plug-in here is what registers it."""
from . import design, encryption, exposed, headers

__all__ = ["design", "encryption", "exposed", "headers"]
