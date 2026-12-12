"""The result type shared by all static checks."""

from dataclasses import dataclass
from pathlib import Path

from agent_evals.constants import Check


@dataclass(frozen=True, slots=True, order=True)
class Finding:
    """One problem found by a static check.

    Attributes:
        check: The check that found it.
        path: File or folder at fault, relative to the repository root.
        message: What is wrong.
    """

    check: Check
    path: str
    message: str

    @property
    def key(self) -> str:
        """Identity used in the known gaps file, independent of the message."""
        return f"{self.check} {self.path}"


def finding(check: Check, path: Path, root: Path, message: str) -> Finding:
    """Build a finding with a repository-relative path.

    Args:
        check: The check that found the problem.
        path: File or folder at fault.
        root: Repository root.
        message: What is wrong.

    Returns:
        The finding.
    """
    return Finding(check, path.relative_to(root).as_posix(), message)
