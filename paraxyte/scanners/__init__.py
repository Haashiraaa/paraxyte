"""Importing a plug-in here is what registers it."""
from . import bandit, gitleaks, opengrep, osv, ruff

__all__ = ["bandit", "gitleaks", "opengrep", "osv", "ruff"]
