"""Build the throwaway repository an agent works in, and read back what it wrote."""

import shutil
import subprocess
from pathlib import Path

from agent_evals.constants import DISCOVERY_DIRS, MAX_ARTIFACT_CHARS, SUPERPOWERS_DIR, Phase


def _mount(skill_dir: Path, workdir: Path) -> None:
    """Copy a skill into every agent discovery directory, leaving its evals behind.

    Args:
        skill_dir: Folder holding the skill's ``SKILL.md``.
        workdir: Repository the agent will run in.
    """
    for discovery_dir in DISCOVERY_DIRS:
        shutil.copytree(skill_dir, workdir / discovery_dir / skill_dir.name, ignore=shutil.ignore_patterns("evals"))


def prepare(workdir: Path, fixtures: Path, skill_dir: Path, phase: Phase, superpowers: Path = SUPERPOWERS_DIR) -> None:
    """Create the agent's repository from fixtures and mount skills for the phase.

    Args:
        workdir: Directory to create. It must not exist yet.
        fixtures: Files the repository starts with.
        skill_dir: Skill under test.
        phase: ``RED`` mounts nothing, ``COMPOSE`` also mounts superpowers.
        superpowers: Folder of superpowers skills.

    Raises:
        FileNotFoundError: If composing and the superpowers folder is missing.
    """
    shutil.copytree(fixtures, workdir)
    # Codex refuses to run outside a Git repository.
    subprocess.run(["git", "init", "--quiet", str(workdir)], check=True)
    if phase is Phase.RED:
        return
    _mount(skill_dir, workdir)
    if phase is Phase.COMPOSE:
        if not superpowers.is_dir():
            raise FileNotFoundError(f"superpowers skills not found: {superpowers}")
        for other in sorted(path for path in superpowers.iterdir() if path.is_dir()):
            _mount(other, workdir)


def collect_changes(workdir: Path, fixtures: Path) -> str:
    """Return the files the agent added or changed, ignoring Git data and mounted skills.

    Args:
        workdir: Repository the agent ran in.
        fixtures: Files the repository started with.

    Returns:
        Each changed file under a ``--- path`` header, truncated to a bounded size.
    """
    skipped = (".git", *DISCOVERY_DIRS)
    parts: list[str] = []
    for path in sorted(workdir.rglob("*")):
        relative = path.relative_to(workdir)
        if not path.is_file() or path.is_symlink() or any(relative.is_relative_to(skip) for skip in skipped):
            continue
        original = fixtures / relative
        if original.is_file() and original.read_bytes() == path.read_bytes():
            continue
        parts.append(f"--- {relative.as_posix()}\n{path.read_text(errors='replace')}")
    return "\n".join(parts)[:MAX_ARTIFACT_CHARS]
