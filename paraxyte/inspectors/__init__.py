"""Importing a plug-in here is what registers it."""
from . import accounts, files, firewall, ports, postgres, ssh, updates

__all__ = ["accounts", "files", "firewall", "ports", "postgres", "ssh", "updates"]
