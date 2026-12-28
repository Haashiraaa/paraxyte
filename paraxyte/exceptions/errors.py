"""Every error Paraxyte raises on purpose."""
from __future__ import annotations


class ParaxyteError(Exception):
    """Base of them all. The message says what is wrong and what to do."""


class PluginDefinitionError(ParaxyteError, TypeError):
    """A plug-in is written wrong."""


class UnknownPlugin(ParaxyteError, KeyError):
    """No plug-in has that name."""

    __str__ = Exception.__str__  # KeyError would put quotes around the message


class SourceError(ParaxyteError, ValueError):
    """The project to check cannot be read."""


class ScannerMissing(ParaxyteError, FileNotFoundError):
    """The program a scanner needs is not installed."""

    __str__ = Exception.__str__


class ScanFailed(ParaxyteError, RuntimeError):
    """A scanner ran but gave no result that can be trusted."""


class SettingsError(ParaxyteError, ValueError):
    """The settings file has a mistake in it."""


class DownloadFailed(ParaxyteError, OSError):
    """A scanner's program could not be installed."""
