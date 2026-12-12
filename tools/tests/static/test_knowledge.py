"""Tests for the OKF knowledge file check."""

import json
from pathlib import Path

import pytest
from agent_evals.constants import Check
from agent_evals.static_gate import run_checks
from conftest import write

VALID = {
    "version": "pipeviz.okf/v1",
    "name": "demo",
    "components": [
        {"id": "api", "name": "api", "kind": "repo", "criticality": 4},
        {"id": "ci", "name": "CI", "kind": "pipeline"},
    ],
    "links": [{"id": "api-ci", "from": "api", "to": "ci", "kind": "triggers"}],
    "risk_rules": [{"category": "payments", "contains": ["payment"], "weight": 9}],
}


def broken(**changes: object) -> dict[str, object]:
    """Return the valid document with some fields replaced.

    Args:
        **changes: Fields to replace.

    Returns:
        A new document.
    """
    return VALID | changes


def test_valid_knowledge_file_passes(repo: Path) -> None:
    """A document that follows the format has no findings."""
    write(repo, "docs/system.okf.json", json.dumps(VALID))

    assert run_checks(repo) == []


@pytest.mark.parametrize(
    "document",
    [
        broken(version="pipeviz.okf/v0"),
        broken(components=[{"id": "Api", "kind": "repo"}]),
        broken(components=[*VALID["components"], {"id": "ci", "kind": "pipeline"}]),  # type: ignore[list-item]
        broken(components=[{"id": "api", "kind": "laptop"}, {"id": "ci", "kind": "pipeline"}]),
        broken(components=[{"id": "api", "kind": "repo", "criticality": 9}, {"id": "ci", "kind": "pipeline"}]),
        broken(links=[{"id": "api-db", "from": "api", "to": "db", "kind": "calls"}]),
        broken(
            links=[
                {"id": "a", "from": "api", "to": "ci", "kind": "triggers"},
                {"id": "b", "from": "ci", "to": "api", "kind": "deploys"},
            ]
        ),
        broken(risk_rules=[{"category": "payments", "contains": [], "weight": 11}]),
        broken(links="api-ci"),
    ],
)
def test_each_defect_is_reported(repo: Path, document: dict[str, object]) -> None:
    """Every rule of the format produces a knowledge finding."""
    write(repo, "knowledge.json", json.dumps(document))

    assert {item.check for item in run_checks(repo)} == {Check.KNOWLEDGE}


def test_invalid_json_and_tool_folders(repo: Path) -> None:
    """Unparseable files are reported, and files in skipped folders are ignored."""
    write(repo, "a/knowledge.json", "{")
    write(repo, ".venv/lib/knowledge.json", "{")

    assert [item.path for item in run_checks(repo)] == ["a/knowledge.json"]
