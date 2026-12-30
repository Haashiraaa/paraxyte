"""Importing a plug-in here is what registers it."""
from . import design, encryption, exposed, headers, secrets, software

__all__ = ["design", "encryption", "exposed", "headers", "secrets", "software"]
