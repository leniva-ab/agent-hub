"""Inspect solver that runs a coding agent CLI in an isolated repository."""

import asyncio
import os
import shlex
import signal
import tempfile
from collections.abc import Mapping
from pathlib import Path

from inspect_ai.solver import Generate, Solver, TaskState, solver
from loguru import logger

from agent_evals.constants import (
    AGENT_TIMEOUT_SECONDS,
    BASE_ENV_VARS,
    BEDROCK_AGENT,
    BEDROCK_ENV_VARS,
    DEFAULT_AGENT_CMD,
    DEFAULT_AGENT_MODEL,
    EnvVar,
    Phase,
)
from agent_evals.workspace import collect_changes, prepare


def uses_bedrock(agent_cmd: list[str]) -> bool:
    """Tell whether the agent authenticates to Bedrock with AWS credentials.

    Args:
        agent_cmd: Agent command line.

    Returns:
        ``True`` for Claude Code.
    """
    return Path(agent_cmd[0]).name == BEDROCK_AGENT


def agent_env(agent_cmd: list[str], environ: Mapping[str, str], home: Path) -> dict[str, str]:
    """Build the agent's environment from an allowlist, so other secrets stay out.

    Args:
        agent_cmd: Agent command line; only Claude Code receives AWS credentials.
        environ: Environment of the harness.
        home: Empty home directory for this run.

    Returns:
        The environment for the agent process.
    """
    bedrock = uses_bedrock(agent_cmd)
    allowed = (*BASE_ENV_VARS, *(BEDROCK_ENV_VARS if bedrock else ()))
    env = {name: environ[name] for name in allowed if name in environ} | {"HOME": str(home)}
    if bedrock:
        env = {"ANTHROPIC_MODEL": DEFAULT_AGENT_MODEL} | env | {"CLAUDE_CODE_USE_BEDROCK": "1"}
    return env


async def run_agent(command: list[str], cwd: Path, env: dict[str, str], seconds: float) -> tuple[int, str, str]:
    """Run the agent, killing its whole process group if it exceeds the time limit.

    Args:
        command: Executable and arguments.
        cwd: Working directory.
        env: Complete environment of the process.
        seconds: Time limit.

    Returns:
        Exit code, standard output and standard error.
    """
    process = await asyncio.create_subprocess_exec(
        *command,
        cwd=cwd,
        env=env,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), seconds)
    except TimeoutError:
        os.killpg(process.pid, signal.SIGKILL)
        await process.wait()
        logger.warning("agent exceeded {} seconds: {}", seconds, command[0])
        return 124, "", "agent timed out"
    return process.returncode or 0, stdout.decode(errors="replace"), stderr.decode(errors="replace")


@solver
def isolated_agent(skill_dir: str, fixtures: str) -> Solver:
    """Solve a sample with the agent named by ``EVAL_AGENT_CMD``.

    Args:
        skill_dir: Folder of the skill under test.
        fixtures: Folder the agent's repository is created from.

    Returns:
        A solver whose completion is the agent's output followed by the files it changed.
    """

    async def solve(state: TaskState, generate: Generate) -> TaskState:  # noqa: ARG001
        agent_cmd = shlex.split(os.getenv(EnvVar.AGENT_CMD) or DEFAULT_AGENT_CMD)
        phase = Phase(os.getenv(EnvVar.PHASE, Phase.GREEN))
        with tempfile.TemporaryDirectory() as tmp:
            home, workdir = Path(tmp, "home"), Path(tmp, "repo")
            home.mkdir()
            prepare(workdir, Path(fixtures), Path(skill_dir), phase)
            code, stdout, stderr = await run_agent(
                [*agent_cmd, state.input_text],
                workdir,
                agent_env(agent_cmd, os.environ, home),
                AGENT_TIMEOUT_SECONDS,
            )
            state.output.completion = f"{stdout}\n{collect_changes(workdir, Path(fixtures))}"
        state.metadata |= {"exit_code": code, "stderr": stderr, "phase": phase.value}
        return state

    return solve
