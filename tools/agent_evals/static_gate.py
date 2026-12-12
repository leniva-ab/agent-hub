"""Run all static checks and fail on any problem. No agent, model or credentials are needed."""

from collections.abc import Callable, Iterable
from pathlib import Path

import click
from loguru import logger

from agent_evals.cases import check_evals
from agent_evals.components import check_frontmatter, check_hooks, check_links, check_plugins
from agent_evals.constants import REPO_ROOT
from agent_evals.findings import Finding
from agent_evals.knowledge import check_knowledge

CHECKS: tuple[Callable[[Path], Iterable[Finding]], ...] = (
    check_frontmatter,
    check_links,
    check_hooks,
    check_plugins,
    check_knowledge,
    check_evals,
)


def run_checks(root: Path) -> list[Finding]:
    """Run every static check.

    Args:
        root: Repository root.

    Returns:
        All findings in a stable order.
    """
    return sorted(item for check in CHECKS for item in check(root))


@click.command()
@click.option("--root", type=click.Path(path_type=Path, exists=True, file_okay=False), default=REPO_ROOT)
def main(root: Path) -> None:
    """Check skills, agents, hooks, plugins, knowledge files and eval cases without running any agent."""
    findings = run_checks(root.resolve())
    for item in findings:
        logger.error("{}: {}", item.key, item.message)
    if findings:
        raise click.ClickException(f"{len(findings)} problem(s)")
    logger.info("static checks passed")


if __name__ == "__main__":
    main()
