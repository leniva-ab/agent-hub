"""Tests for the agent process wrapper."""

import asyncio
import sys
from pathlib import Path

from agent_evals.agent import agent_env, run_agent


def test_claude_gets_temporary_aws_credentials_and_no_api_keys(tmp_path: Path) -> None:
    """Bedrock is selected and API keys never reach the agent."""
    environ = {"AWS_SESSION_TOKEN": "t", "ANTHROPIC_API_KEY": "k", "GITHUB_TOKEN": "g"}
    env = agent_env(["claude", "-p"], environ, tmp_path)
    assert env["AWS_SESSION_TOKEN"] == "t"
    assert env["CLAUDE_CODE_USE_BEDROCK"] == "1"
    assert not {"ANTHROPIC_API_KEY", "GITHUB_TOKEN"} & env.keys()


def test_other_agents_get_no_credentials(tmp_path: Path) -> None:
    """Only the Bedrock agent is given AWS credentials."""
    env = agent_env(["codex", "exec"], {"PATH": "/bin", "AWS_SESSION_TOKEN": "t"}, tmp_path)
    assert env == {"PATH": "/bin", "HOME": str(tmp_path)}


def test_run_agent_reports_timeout(tmp_path: Path) -> None:
    """A hung agent is killed and scored as failed."""
    command = [sys.executable, "-c", "import time; time.sleep(30)"]
    assert asyncio.run(run_agent(command, tmp_path, {}, 0.2))[0] == 124
