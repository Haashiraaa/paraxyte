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


class SignInFailed(ParaxyteError, PermissionError):
    """An account could not be connected, or the connection has ended."""


class ScannerMissing(ParaxyteError, FileNotFoundError):
    """The program a scanner needs is not installed."""

    __str__ = Exception.__str__


class ScanFailed(ParaxyteError, RuntimeError):
    """A scanner ran but gave no result that can be trusted."""


class ServerError(ParaxyteError, ConnectionError):
    """The server to check cannot be reached, or is not the one that was asked for."""


class SiteNotYours(ParaxyteError, PermissionError):
    """The person has not said that the site is theirs, or that they may check it."""


class SandboxMissing(ParaxyteError, FileNotFoundError):
    """There is no sandbox to run a project's tests in."""

    __str__ = Exception.__str__


class SandboxFailed(ParaxyteError, RuntimeError):
    """The sandbox could not be made ready for a project."""


class ChangeRefused(ParaxyteError, ValueError):
    """A change to a project cannot be applied as it is written."""


class SettingsError(ParaxyteError, ValueError):
    """The settings file has a mistake in it."""


class DownloadFailed(ParaxyteError, OSError):
    """A scanner's program could not be installed."""
