"""Static checks for eval cases and for eval coverage of skills and agents.

The cases are the ``claude plugin eval`` layout: ``evals/<case>/prompt.md`` with ``graders/*.md``.
"""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from agent_evals.components import agent_files, skill_files
from agent_evals.constants import Check
from agent_evals.documents import Document, read_document
from agent_evals.findings import Finding, finding

REGEX_FLAGS = {"i": re.IGNORECASE, "m": re.MULTILINE, "s": re.DOTALL}
TOOL_ARGUMENTS = {"Skill": "skill", "Agent": "subagent_type"}


@dataclass(slots=True)
class CaseReport:
    """What was learned from one plugin's eval cases.

    Attributes:
        findings: Broken cases and graders.
        covered: Skill and agent files that at least one case expects to be used.
    """

    findings: list[Finding] = field(default_factory=list)
    covered: set[Path] = field(default_factory=set)


def compile_grader(meta: dict[str, object], key: str) -> re.Pattern[str]:
    """Compile a grader's pattern with its flags.

    Args:
        meta: Grader frontmatter.
        key: Field holding the pattern.

    Returns:
        The compiled pattern.

    Raises:
        ValueError: If the pattern is missing, invalid or uses an unknown flag.
    """
    pattern, flags = meta.get(key), str(meta.get("flags", ""))
    if not isinstance(pattern, str) or not pattern:
        raise ValueError(f"{key} is missing")
    if unknown := set(flags) - REGEX_FLAGS.keys():
        raise ValueError(f"unknown flags: {''.join(sorted(unknown))}")
    try:
        return re.compile(pattern, sum(REGEX_FLAGS[flag] for flag in set(flags)))
    except re.error as error:
        raise ValueError(f"invalid {key}: {error.msg}") from error


def expected_components(grader: Document, plugin: Path) -> set[Path]:
    """Find the skills or agents that a ``tool_used`` grader expects to be used.

    Args:
        grader: A ``tool_used`` grader.
        plugin: Plugin folder that owns the case.

    Returns:
        The matching files, or nothing for graders that do not name a component.

    Raises:
        ValueError: If the grader expects a component that the plugin does not have.
    """
    argument = TOOL_ARGUMENTS.get(str(grader.meta.get("tool")))
    if argument is None or grader.meta.get("max") == 0 or "input_match" not in grader.meta:
        return set()
    pattern = compile_grader(grader.meta, "input_match")
    root = plugin.parents[1]
    if argument == "skill":
        names = {path: path.parent.name for path in skill_files(root) if plugin in path.parents}
    else:
        names = {path: path.stem for path in agent_files(root) if plugin in path.parents}
    matched = {path for path, name in names.items() if pattern.search(json.dumps({argument: f"{plugin.name}:{name}"}))}
    if argument == "skill" and not matched:
        raise ValueError("input_match matches no skill of this plugin")
    return matched


def check_grader(path: Path, prompt: str, plugin: Path) -> set[Path]:
    """Validate one grader file.

    Args:
        path: Grader file.
        prompt: Prompt of the case.
        plugin: Plugin folder that owns the case.

    Returns:
        Components the grader expects to be used.

    Raises:
        ValueError: If the grader is broken or could pass without any real answer.
    """
    grader = read_document(path)
    match grader.meta.get("type"):
        case "regex":
            pattern = compile_grader(grader.meta, "pattern")
            if pattern.search(""):
                raise ValueError("pattern matches an empty answer")
            if pattern.search(prompt):
                raise ValueError("pattern matches the prompt, so repeating the question passes")
        case "tool_used":
            if not grader.meta.get("tool"):
                raise ValueError("tool is missing")
            return expected_components(grader, plugin)
        case str():
            pass
        case _:
            raise ValueError("type is missing")
    return set()


def check_cases(root: Path) -> CaseReport:
    """Validate every eval case and record what the cases cover.

    Args:
        root: Repository root.

    Returns:
        Findings and covered components.
    """
    report = CaseReport()
    for case in sorted(path for path in root.glob("plugins/*/evals/*") if path.is_dir() and path.name != "results"):
        plugin = case.parents[1]
        if (case / "case.yaml").is_file():
            continue
        try:
            prompt = read_document(case / "prompt.md").body.strip()
        except (OSError, ValueError) as error:
            report.findings.append(finding(Check.CASE, case / "prompt.md", root, str(error)))
            continue
        graders = sorted(case.glob("graders/*.md"))
        if not prompt:
            report.findings.append(finding(Check.CASE, case / "prompt.md", root, "prompt is empty"))
        if not graders:
            report.findings.append(finding(Check.CASE, case, root, "case has no graders"))
        for grader in graders:
            try:
                report.covered |= check_grader(grader, prompt, plugin)
            except ValueError as error:
                report.findings.append(finding(Check.CASE, grader, root, str(error)))
    return report


def preloaded_skills(agents: set[Path], root: Path) -> set[Path]:
    """Find the skills that covered agents preload through their ``skills`` frontmatter.

    Args:
        agents: Covered files; anything that is not an agent is ignored.
        root: Repository root.

    Returns:
        The preloaded skill files that exist.
    """
    skills = {
        f"{path.parents[2].name}:{path.parent.name}": path for path in skill_files(root) if "plugins" in path.parts
    }
    preloaded: set[Path] = set()
    for agent in agents & set(agent_files(root)):
        names = read_document(agent).meta.get("skills")
        if not isinstance(names, list):
            continue
        preloaded |= {skills[name] for name in names if isinstance(name, str) and name in skills}
    return preloaded


def check_evals(root: Path) -> Iterator[Finding]:
    """Check the cases and require every skill and agent to have one.

    A skill that a covered agent preloads counts as covered.

    Args:
        root: Repository root.

    Yields:
        Case findings, then one finding per component without an eval.
    """
    report = check_cases(root)
    yield from report.findings
    covered = report.covered | preloaded_skills(report.covered, root)
    harness_covered = {path for path in skill_files(root) if (path.parent / "evals" / "test_skill.py").is_file()}
    for path in [*skill_files(root), *agent_files(root)]:
        if path not in covered | harness_covered:
            yield finding(Check.COVERAGE, path, root, "no eval case expects this to be used")
