"""Tests for workspace setup and change collection."""

from pathlib import Path

import pytest
from agent_evals.constants import DISCOVERY_DIRS, Phase
from agent_evals.workspace import collect_changes, prepare


def test_green_mounts_skill_without_its_evals(layout: dict[str, Path]) -> None:
    """The agent sees the skill but never the expected answers."""
    repo = layout["repo"]
    prepare(repo, layout["fixtures"], layout["skill"], Phase.GREEN)
    for discovery_dir in DISCOVERY_DIRS:
        assert (repo / discovery_dir / "skill" / "SKILL.md").is_file()
        assert not (repo / discovery_dir / "skill" / "evals").exists()
    assert (repo / ".git").is_dir()


def test_red_mounts_nothing(layout: dict[str, Path]) -> None:
    """The baseline run has no skills."""
    prepare(layout["repo"], layout["fixtures"], layout["skill"], Phase.RED)
    assert not any((layout["repo"] / discovery_dir).exists() for discovery_dir in DISCOVERY_DIRS)


def test_compose_requires_superpowers(layout: dict[str, Path]) -> None:
    """A missing superpowers folder is an error, not a silent isolated run."""
    with pytest.raises(FileNotFoundError):
        prepare(layout["repo"], layout["fixtures"], layout["skill"], Phase.COMPOSE, layout["repo"] / "nope")


def test_changes_include_only_new_or_edited_files(layout: dict[str, Path]) -> None:
    """Unchanged fixtures and mounted skills are left out."""
    repo = layout["repo"]
    prepare(repo, layout["fixtures"], layout["skill"], Phase.GREEN)
    assert collect_changes(repo, layout["fixtures"]) == ""
    (repo / "deploy.yml").write_text("role-to-assume: x")
    assert collect_changes(repo, layout["fixtures"]) == "--- deploy.yml\nrole-to-assume: x"
