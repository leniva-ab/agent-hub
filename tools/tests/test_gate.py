"""Tests for eval discovery."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from agent_evals import gate
from agent_evals.constants import Phase
from agent_evals.gate import find_evals, main
from click.testing import CliRunner


@pytest.mark.parametrize("name", ["../x", "a b", "$(id)", "missing"])
def test_find_evals_rejects_bad_or_unknown_names(name: str, tmp_path: Path) -> None:
    """A typo or injection attempt fails instead of passing with nothing run."""
    with pytest.raises(ValueError):
        find_evals(name, tmp_path)


@pytest.mark.parametrize("phase", list(Phase))
def test_cli_accepts_every_phase(phase: Phase) -> None:
    """The phase names used in Taskfile.yml are valid options."""
    result = CliRunner().invoke(main, ["--phase", phase.value, "--skill", "missing"])
    assert result.exit_code == 1
    assert "no eval files match" in result.output


@pytest.mark.parametrize(
    ("phase", "evals_pass", "exit_code"),
    [
        (Phase.RED, False, 0),
        (Phase.RED, True, 1),
        (Phase.GREEN, True, 0),
        (Phase.GREEN, False, 1),
        (Phase.COMPOSE, True, 0),
        (Phase.COMPOSE, False, 1),
    ],
)
def test_gate_verdict_depends_on_phase(
    phase: Phase, evals_pass: bool, exit_code: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RED succeeds only when the evals fail; GREEN and COMPOSE only when they pass."""
    log = SimpleNamespace(eval=SimpleNamespace(task_file="test_skill.py", task="suite"))
    monkeypatch.setenv("EVAL_AGENT_CMD", "stub-agent")
    monkeypatch.setenv("EVAL_PHASE", "")
    monkeypatch.setenv("EVAL_JUDGE_MODEL", "")
    monkeypatch.setattr(gate, "find_evals", lambda _skill: [Path("test_skill.py")])
    monkeypatch.setattr(gate, "inspect_eval", lambda *_args, **_kwargs: [log])
    monkeypatch.setattr(gate, "meets_threshold", lambda _log: evals_pass)
    result = CliRunner().invoke(gate.main, ["--phase", phase.value, "--judge", "stub/judge"])
    assert result.exit_code == exit_code, result.output
