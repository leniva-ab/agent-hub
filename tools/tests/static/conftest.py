"""Fixtures for the static check tests: a small valid repository on disk."""

import json
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

SKILL_GRADER = """---
type: tool_used
tool: Skill
input_match: '"skill"\\s*:\\s*"(?:[\\w-]+:)?greet"'
---
"""


def write(root: Path, name: str, text: str) -> None:
    """Write a file, creating its folders.

    Args:
        root: Repository root.
        name: Path relative to the root.
        text: File content.
    """
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Iterator[Path]:
    """Create a repository with one plugin that passes every check, and remove it afterwards.

    Args:
        tmp_path: Per-test directory.

    Yields:
        The repository root.
    """
    root = tmp_path / "repo"
    case = "plugins/demo/evals/greets"
    files = {
        ".claude-plugin/marketplace.json": json.dumps({"plugins": [{"name": "demo"}]}),
        "release-please-config.json": json.dumps({"packages": {"plugins/demo": {}}}),
        ".release-please-manifest.json": json.dumps({"plugins/demo": "1.0.0"}),
        "plugins/demo/.claude-plugin/plugin.json": json.dumps({"name": "demo"}),
        "plugins/demo/skills/greet/SKILL.md": "---\nname: greet\ndescription: Use when greeting.\n---\nBody\n",
        f"{case}/prompt.md": "---\nruns: 1\n---\n\nSay hello to the team.\n",
        f"{case}/graders/fired.md": SKILL_GRADER,
    }
    for name, text in files.items():
        write(root, name, text)
    yield root
    shutil.rmtree(root)
