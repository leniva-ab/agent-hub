"""Static checks for skills, agents, hooks and plugin registration."""

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from agent_evals.constants import MAX_DESCRIPTION_CHARS, PLUGIN_ROOT_VAR, Check
from agent_evals.documents import read_document
from agent_evals.findings import Finding, finding

LINK = re.compile(r"\]\((?!<|#|[a-z][a-z0-9+.-]*:)([^)#\s]+)")
CODE_FENCE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
HOOK_SCRIPT = re.compile(re.escape(PLUGIN_ROOT_VAR) + r"""([^\s"'\\]+)""")


def skill_files(root: Path) -> list[Path]:
    """List every ``SKILL.md`` in the repository's plugins and root skills.

    Args:
        root: Repository root.

    Returns:
        The files in path order.
    """
    return sorted([*root.glob("plugins/*/skills/*/SKILL.md"), *root.glob("skills/*/SKILL.md")])


def agent_files(root: Path) -> list[Path]:
    """List every plugin agent definition.

    Args:
        root: Repository root.

    Returns:
        The files in path order.
    """
    return sorted(root.glob("plugins/*/agents/*.md"))


def check_frontmatter(root: Path) -> Iterator[Finding]:
    """Check that skills and agents declare a matching name and a description.

    Args:
        root: Repository root.

    Yields:
        One finding per broken file.
    """
    named = [(path, path.parent.name) for path in skill_files(root)]
    named += [(path, path.stem) for path in agent_files(root)]
    for path, name in named:
        try:
            meta = read_document(path).meta
        except ValueError as error:
            yield finding(Check.FRONTMATTER, path, root, str(error))
            continue
        description = meta.get("description")
        if meta.get("name") != name:
            yield finding(Check.FRONTMATTER, path, root, f"name must be {name!r}")
        elif not isinstance(description, str) or not description.strip():
            yield finding(Check.FRONTMATTER, path, root, "description is missing")
        elif len(description) > MAX_DESCRIPTION_CHARS:
            yield finding(Check.FRONTMATTER, path, root, f"description exceeds {MAX_DESCRIPTION_CHARS} characters")


def check_links(root: Path) -> Iterator[Finding]:
    """Check that relative links in skills, agents and knowledge files resolve.

    Args:
        root: Repository root.

    Yields:
        One finding per broken link.
    """
    knowledge = [*root.glob("AGENTS.md"), *root.glob("examples/**/AGENTS.md")]
    for path in [*skill_files(root), *agent_files(root), *sorted(knowledge)]:
        for target in LINK.findall(CODE_FENCE.sub("", path.read_text(encoding="utf-8"))):
            if not (path.parent / target).exists():
                yield finding(Check.LINK, path, root, f"broken link: {target}")


def check_hooks(root: Path) -> Iterator[Finding]:
    """Check that hook files are valid JSON and point at scripts that exist.

    Args:
        root: Repository root.

    Yields:
        One finding per problem.
    """
    for path in sorted(root.glob("plugins/*/hooks/hooks.json")):
        text = path.read_text(encoding="utf-8")
        try:
            json.loads(text)
        except json.JSONDecodeError as error:
            yield finding(Check.HOOK, path, root, f"invalid JSON: {error.msg}")
            continue
        for script in HOOK_SCRIPT.findall(text):
            if not (path.parents[1] / script).is_file():
                yield finding(Check.HOOK, path, root, f"missing script: {script}")


def check_plugins(root: Path) -> Iterator[Finding]:
    """Check that every plugin is named after its folder and registered for release.

    Args:
        root: Repository root.

    Yields:
        One finding per missing registration.
    """

    def load(name: str) -> dict[str, Any]:
        data: dict[str, Any] = json.loads((root / name).read_text(encoding="utf-8"))
        return data

    listed = {entry["name"] for entry in load(".claude-plugin/marketplace.json")["plugins"]}
    released = load("release-please-config.json")["packages"]
    versioned = load(".release-please-manifest.json")
    for plugin in sorted(path for path in root.glob("plugins/*") if path.is_dir()):
        key = f"plugins/{plugin.name}"
        try:
            declared = load(f"{key}/.claude-plugin/plugin.json").get("name")
        except (OSError, json.JSONDecodeError):
            declared = None
        problems = {
            "plugin.json is missing, invalid or misnamed": declared != plugin.name,
            "not listed in marketplace.json": plugin.name not in listed,
            "not in release-please-config.json": key not in released,
            "not in .release-please-manifest.json": key not in versioned,
        }
        for message, failed in problems.items():
            if failed:
                yield finding(Check.PLUGIN, plugin, root, message)
