"""Static checks for Open Knowledge Format (OKF) files, the ``pipeviz.okf/v1`` system map.

The rules follow pipeviz ``docs/okf.md``: ids, kinds, link ends, a link graph without cycles,
criticality 1 to 5 and risk weights 1 to 10.
"""

import json
import re
from collections.abc import Iterator
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

from agent_evals.constants import (
    OKF_COMPONENT_KINDS,
    OKF_CRITICALITY,
    OKF_GLOBS,
    OKF_LINK_KINDS,
    OKF_RISK_WEIGHT,
    OKF_VERSION,
    SKIPPED_DIRS,
    Check,
)
from agent_evals.findings import Finding, finding

OKF_ID = re.compile(r"[a-z0-9][a-z0-9._-]*")


def knowledge_files(root: Path) -> list[Path]:
    """List OKF files outside tool and dependency folders.

    Args:
        root: Repository root.

    Returns:
        The files in path order.
    """
    found = {path for pattern in OKF_GLOBS for path in root.rglob(pattern)}
    return sorted(path for path in found if not SKIPPED_DIRS & set(path.relative_to(root).parts))


def entries(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    """Return a list of objects from the document, or fail if it is not one.

    Args:
        data: The OKF document.
        key: Field holding the list.

    Returns:
        The objects, empty when the field is absent.

    Raises:
        ValueError: If the field is not a list of objects.
    """
    items = data.get(key, [])
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError(f"{key} must be a list of objects")
    return items


def unique_ids(items: list[dict[str, Any]], key: str) -> Iterator[str]:
    """Check ids of one list.

    Args:
        items: Components or links.
        key: Name of the list, for messages.

    Yields:
        One problem per invalid or repeated id.
    """
    seen: set[str] = set()
    for item in items:
        item_id = item.get("id")
        if not isinstance(item_id, str) or not OKF_ID.fullmatch(item_id):
            yield f"{key}: invalid id {item_id!r}"
        elif item_id in seen:
            yield f"{key}: duplicate id {item_id!r}"
        seen.add(str(item_id))


def okf_problems(data: object) -> Iterator[str]:
    """Check one OKF document.

    Args:
        data: Parsed JSON.

    Yields:
        One message per problem.
    """
    if not isinstance(data, dict):
        yield "document must be an object"
        return
    if data.get("version") != OKF_VERSION:
        yield f"version must be {OKF_VERSION!r}"
    try:
        components, links, rules = (entries(data, key) for key in ("components", "links", "risk_rules"))
    except ValueError as error:
        yield str(error)
        return
    yield from unique_ids(components, "components")
    yield from unique_ids(links, "links")
    ids = {item.get("id") for item in components}
    graph: dict[str, set[str]] = {str(item_id): set() for item_id in ids}
    for item in components:
        if item.get("kind") not in OKF_COMPONENT_KINDS:
            yield f"component {item.get('id')!r}: unknown kind {item.get('kind')!r}"
        if "criticality" in item and item["criticality"] not in OKF_CRITICALITY:
            yield f"component {item.get('id')!r}: criticality must be 1 to 5"
    for item in links:
        if item.get("kind") not in OKF_LINK_KINDS:
            yield f"link {item.get('id')!r}: unknown kind {item.get('kind')!r}"
        ends = item.get("from"), item.get("to")
        if missing := [end for end in ends if end not in ids]:
            yield f"link {item.get('id')!r}: unknown component {missing[0]!r}"
        else:
            graph[str(ends[1])].add(str(ends[0]))
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        yield f"links form a cycle: {' -> '.join(map(str, error.args[1]))}"
    for rule in rules:
        if rule.get("weight") not in OKF_RISK_WEIGHT:
            yield f"risk rule {rule.get('category')!r}: weight must be 1 to 10"
        if not isinstance(rule.get("contains"), list) or not rule["contains"]:
            yield f"risk rule {rule.get('category')!r}: contains must be a non-empty list"


def check_knowledge(root: Path) -> Iterator[Finding]:
    """Check every OKF knowledge file in the repository.

    Args:
        root: Repository root.

    Yields:
        One finding per problem.
    """
    for path in knowledge_files(root):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            yield finding(Check.KNOWLEDGE, path, root, f"invalid JSON: {error.msg}")
            continue
        for message in okf_problems(data):
            yield finding(Check.KNOWLEDGE, path, root, message)
