"""Tests for eval discovery."""

from pathlib import Path

import pytest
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
