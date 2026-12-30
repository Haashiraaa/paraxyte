"""Sentences that every reporter uses, so they all say the same thing."""
from __future__ import annotations

from collections.abc import Sequence

from paraxyte.schemas import Finding, FixResult, Report, Severity, Skipped


def verdict(report: Report) -> str:
    """The report in one sentence. It never says "ready" when a check did not run."""
    critical, high = report.count(Severity.CRITICAL), report.count(Severity.HIGH)
    no = "Not safe yet" if report.inside else "Not ready to go live"
    if critical:
        return f"{no}. Fix {plural(critical, 'critical issue')} first."
    if high:
        return f"{no}. Fix {plural(high, 'serious issue')} first."
    if report.skipped or report.unread:
        return "No serious issues found, but not everything was checked."
    return "No serious issues found."


def not_run(skipped: Sequence[Skipped]) -> str:
    """Names the checks that did not run, to stand next to the verdict. Empty when all of them ran."""
    names = ", ".join(f"{skip.checks} ({skip.scanner})" for skip in skipped)
    return f"{plural(len(skipped), 'check')} did not run: {names}." if skipped else ""


def not_read(report: Report) -> str:
    """Names the languages that no scanner knows, to stand next to the verdict. Empty when there are none."""
    if not report.unread:
        return ""
    names = listed([f"{language.name} ({plural(language.files, 'file')})" for language in report.unread])
    return f"Not checked for mistakes: {names}."


def listed(names: Sequence[str]) -> str:
    return " and ".join(filter(None, [", ".join(names[:-1]), names[-1]])) if names else ""


def limits(report: Report) -> str:
    """What a clean report does not mean."""
    if report.inside:
        return (
            "These checks read the settings of the server itself. They do not read your code or try to break in, so a "
            "clean report is not proof that a server is safe."
        )
    if report.live:
        return (
            "These checks look at the server from the outside, and do not try to break in. They do not read "
            "the code, so a clean report is not proof that a system is safe."
        )
    return (
        "These checks read the code. They do not attack the running app or look at the server, so a clean "
        "report is not proof that a system is safe."
    )


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun.replace(' or ', 's or ')}s"


def where(finding: Finding) -> str:
    return f"{finding.file}, line {finding.line}" if finding.line else finding.file


def fix_verdict(result: FixResult) -> str:
    """A check that did not run could have found a new problem, so it is named right here."""
    return f"{outcome(result)} {not_run(result.skipped)}".rstrip()


def outcome(result: FixResult) -> str:
    """Only says "works" when the project's own tests passed too."""
    if not result.solved:
        return "This does not solve any problem that was found."
    if result.added:
        broken = " The project's tests fail too." if result.tests_after.passed is False else ""
        return f"This solves something but causes {plural(len(result.added), 'new problem')}.{broken}"
    if result.tests_after.passed:
        return "It works: the problem is gone, nothing new was found, and the project's tests pass."
    if result.tests_after.passed is None:
        return "The problem is gone and nothing new was found, but no tests ran, so the app may be broken."
    if result.tests_before.passed is False:
        return "The problem is gone, but the project's tests fail. They already failed before this change."
    if result.tests_before.passed is None:
        return "The problem is gone, but the project's tests fail. They could not run before this change."
    return "The problem is gone, but the project's tests fail, so this change breaks something."
