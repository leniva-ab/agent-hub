"""Read Markdown files that start with YAML frontmatter."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

FRONTMATTER = re.compile(r"\A---\n(.*?)\n---(?:\n|\Z)", re.DOTALL)


@dataclass(frozen=True, slots=True)
class Document:
    """A Markdown file split into metadata and body.

    Attributes:
        meta: Parsed frontmatter.
        body: Text after the frontmatter.
    """

    meta: dict[str, object]
    body: str


def read_document(path: Path) -> Document:
    """Parse one Markdown file.

    Args:
        path: File to read.

    Returns:
        The parsed document.

    Raises:
        ValueError: If the frontmatter is missing, is not valid YAML or is not a mapping.
    """
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER.match(text)
    if match is None:
        raise ValueError("no frontmatter")
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        problem = getattr(error, "problem", None) or "unreadable"
        raise ValueError(f"invalid YAML: {problem}") from error
    if not isinstance(meta, dict):
        raise ValueError("frontmatter is not a mapping")  # noqa: TRY004 - callers handle one error type
    return Document(meta, text[match.end() :])
