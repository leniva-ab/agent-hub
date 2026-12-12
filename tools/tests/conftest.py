"""Shared fixtures for the eval harness tests."""

import shutil
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def layout(tmp_path: Path) -> Iterator[dict[str, Path]]:
    """Create a skill, fixtures and superpowers folder, and remove them afterwards.

    Args:
        tmp_path: Per-test directory.

    Yields:
        Paths by role.
    """
    paths = {name: tmp_path / name for name in ("skill", "fixtures", "superpowers", "repo")}
    for folder in ("skill/evals", "fixtures", "superpowers/planning"):
        (tmp_path / folder).mkdir(parents=True)
    (paths["skill"] / "SKILL.md").write_text("skill")
    (paths["skill"] / "evals" / "answers.py").write_text("expected")
    (paths["fixtures"] / "README.md").write_text("start")
    yield paths
    shutil.rmtree(paths["repo"], ignore_errors=True)
