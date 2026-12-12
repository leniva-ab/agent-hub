"""Run skill evals and exit non-zero when the scores do not meet the phase's expectation.

``inspect eval`` exits successfully whatever the scores are, so it cannot gate CI by itself.
"""

import os
import re
import shlex
from collections.abc import Mapping
from pathlib import Path

import click
from inspect_ai import eval as inspect_eval
from inspect_ai.log import EvalLog
from loguru import logger

from agent_evals.agent import uses_bedrock
from agent_evals.constants import DEFAULT_AGENT_CMD, DEFAULT_JUDGE_MODEL, MIN_ACCURACY, REPO_ROOT, EnvVar, Phase

SKILL_PATTERN = re.compile(r"\*|[a-z0-9]+(-[a-z0-9]+)*")


def find_evals(skill: str, root: Path = REPO_ROOT) -> list[Path]:
    """Find the eval files for one skill or for all of them.

    Args:
        skill: Skill folder name, or ``*`` for every skill.
        root: Repository root.

    Returns:
        The matching eval files in name order.

    Raises:
        ValueError: If the name is not a skill name or nothing matches.
    """
    if not SKILL_PATTERN.fullmatch(skill):
        raise ValueError(f"invalid skill name: {skill!r}")
    files = sorted(root.glob(f"skills/{skill}/evals/test_skill.py"))
    if not files:
        raise ValueError(f"no eval files match skill {skill!r}")
    return files


def meets_threshold(log: EvalLog, minimum: float = MIN_ACCURACY) -> bool:
    """Tell whether every scorer in a finished log reached the minimum accuracy.

    Args:
        log: Result of one eval.
        minimum: Lowest accepted accuracy.

    Returns:
        ``True`` if all scorers reached the minimum.

    Raises:
        RuntimeError: If the eval did not complete or produced no scores.
    """
    if log.status != "success" or log.results is None or not log.results.scores:
        raise RuntimeError(f"eval did not complete: {log.eval.task} ({log.status})")
    return all(score.metrics["accuracy"].value >= minimum for score in log.results.scores)


def check_credentials(agent_cmd: str, environ: Mapping[str, str]) -> None:
    """Fail early when the Bedrock agent has no temporary AWS credentials.

    Args:
        agent_cmd: Agent command line.
        environ: Environment of the harness.

    Raises:
        ValueError: If there is no session token, so only long-lived keys or nothing is set.
    """
    if uses_bedrock(shlex.split(agent_cmd)) and "AWS_SESSION_TOKEN" not in environ:
        raise ValueError('no temporary AWS credentials; run: eval "$(aws configure export-credentials --format env)"')


@click.command()
@click.option("--phase", type=click.Choice([item.value for item in Phase]), required=True)
@click.option("--skill", envvar=EnvVar.SKILL, default="*", show_default=True)
@click.option("--judge", envvar=EnvVar.JUDGE_MODEL, default=DEFAULT_JUDGE_MODEL, show_default=True)
@click.option("--epochs", envvar=EnvVar.EPOCHS, type=click.IntRange(min=1), default=3, show_default=True)
def main(phase: str, skill: str, judge: str, epochs: int) -> None:
    """Run the evals and apply the gate: GREEN and COMPOSE must pass, RED must fail."""
    os.environ[EnvVar.PHASE] = phase
    os.environ[EnvVar.JUDGE_MODEL] = judge
    try:
        files = find_evals(skill)
        check_credentials(os.getenv(EnvVar.AGENT_CMD) or DEFAULT_AGENT_CMD, os.environ)
        logs = inspect_eval([str(path) for path in files], model=None, epochs=epochs, fail_on_error=True)
        results = {log.eval.task_file or log.eval.task: meets_threshold(log) for log in logs}
    except (ValueError, RuntimeError) as error:
        raise click.ClickException(str(error)) from error
    wanted = Phase(phase) is not Phase.RED
    unexpected = [name for name, passed in results.items() if passed is not wanted]
    if unexpected:
        raise click.ClickException(f"{phase} gate failed for: {', '.join(unexpected)}")
    logger.info("{} gate passed for {} eval file(s)", phase, len(results))


if __name__ == "__main__":
    main()
