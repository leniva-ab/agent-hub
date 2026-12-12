"""Tests for the static checks."""

from pathlib import Path

import pytest
from agent_evals.constants import Check
from agent_evals.static_gate import main, run_checks
from click.testing import CliRunner
from conftest import write

SKILL = "plugins/demo/skills/greet/SKILL.md"
GRADER = "plugins/demo/evals/greets/graders/answer.md"
HOOKS = "plugins/demo/hooks/hooks.json"


def test_valid_repository_has_no_findings(repo: Path) -> None:
    """A repository that follows the rules passes."""
    assert run_checks(repo) == []


@pytest.mark.parametrize(
    ("name", "text", "check"),
    [
        (SKILL, "---\nname: greet\ndescription: Use when: greeting.\n---\n", Check.FRONTMATTER),
        (SKILL, "---\nname: other\ndescription: Use when greeting.\n---\n", Check.FRONTMATTER),
        (SKILL, "---\nname: greet\ndescription: Use it.\n---\n[x](missing.md)\n", Check.LINK),
        (HOOKS, '{"command": "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gone.py"}', Check.HOOK),
        (HOOKS, "{", Check.HOOK),
        (".release-please-manifest.json", "{}", Check.PLUGIN),
        (GRADER, "---\ntype: regex\npattern: '('\n---\n", Check.CASE),
        (GRADER, "---\ntype: regex\npattern: 'a*'\n---\n", Check.CASE),
        (GRADER, "---\ntype: regex\npattern: 'hello'\nflags: i\n---\n", Check.CASE),
        (GRADER, "---\ntype: tool_used\ntool: Skill\ninput_match: 'renamed'\n---\n", Check.CASE),
        ("plugins/demo/agents/helper.md", "---\nname: helper\ndescription: Helps.\n---\n", Check.COVERAGE),
    ],
)
def test_each_defect_is_reported(repo: Path, name: str, text: str, check: Check) -> None:
    """Every kind of defect produces a finding from its own check."""
    write(repo, name, text)

    assert check in {item.check for item in run_checks(repo)}


AGENT = "plugins/demo/agents/helper.md"
AGENT_GRADER = """---
type: tool_used
tool: Agent
input_match: 'helper'
---
"""


def test_agent_case_covers_preloaded_skill(repo: Path) -> None:
    """A skill counts as covered when an agent with a case preloads it."""
    write(repo, AGENT, "---\nname: helper\ndescription: Helps.\nskills:\n  - demo:extra\n---\n")
    write(repo, "plugins/demo/skills/extra/SKILL.md", "---\nname: extra\ndescription: Use when helping.\n---\n")
    write(repo, "plugins/demo/evals/helps/prompt.md", "---\nruns: 1\n---\nAsk for help.\n")
    write(repo, "plugins/demo/evals/helps/graders/spawned.md", AGENT_GRADER)

    assert run_checks(repo) == []


def test_cli_fails_on_any_finding(repo: Path) -> None:
    """The gate exits 1 when a check reports a problem, and 0 otherwise."""
    arguments = ["--root", str(repo)]

    clean = CliRunner().invoke(main, arguments)
    write(repo, AGENT, "---\nname: helper\ndescription: Helps.\n---\n")
    broken = CliRunner().invoke(main, arguments)

    assert (clean.exit_code, broken.exit_code) == (0, 1)
