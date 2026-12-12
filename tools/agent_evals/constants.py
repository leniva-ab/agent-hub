"""Constants and environment variable names used by the eval harness."""

from enum import StrEnum
from pathlib import Path
from typing import Final


class Phase(StrEnum):
    """Which eval run is being performed."""

    RED = "red"
    GREEN = "green"
    COMPOSE = "compose"


class Check(StrEnum):
    """Static checks that need no agent and no model."""

    FRONTMATTER = "frontmatter"
    LINK = "link"
    HOOK = "hook"
    PLUGIN = "plugin"
    CASE = "case"
    COVERAGE = "coverage"
    KNOWLEDGE = "knowledge"


class EnvVar(StrEnum):
    """Environment variables read or written by the harness."""

    SKILL = "EVAL_SKILL"
    AGENT_CMD = "EVAL_AGENT_CMD"
    JUDGE_MODEL = "EVAL_JUDGE_MODEL"
    EPOCHS = "EVAL_EPOCHS"
    PHASE = "EVAL_PHASE"


REPO_ROOT: Final = Path(__file__).resolve().parents[2]
SUPERPOWERS_DIR: Final = REPO_ROOT / "vendor" / "superpowers" / "skills"
DISCOVERY_DIRS: Final = (".claude/skills", ".github/skills", ".agents/skills", ".kiro/skills")

DEFAULT_AGENT_CMD: Final = "claude --permission-mode acceptEdits -p"
DEFAULT_AGENT_MODEL: Final = "us.anthropic.claude-sonnet-4-6"
DEFAULT_JUDGE_MODEL: Final = "bedrock/us.anthropic.claude-sonnet-4-6"
AGENT_TIMEOUT_SECONDS: Final = 300
MIN_ACCURACY: Final = 1.0
MAX_ARTIFACT_CHARS: Final = 40_000

MAX_DESCRIPTION_CHARS: Final = 1024
PLUGIN_ROOT_VAR: Final = "${CLAUDE_PLUGIN_ROOT}/"
SKIPPED_DIRS: Final = frozenset({".git", ".venv", "node_modules", ".bin", "results"})

OKF_VERSION: Final = "pipeviz.okf/v1"
OKF_GLOBS: Final = ("*.okf.json", "knowledge.json")
OKF_COMPONENT_KINDS: Final = frozenset(
    {"repo", "service", "pipeline", "registry", "cluster", "network", "database", "external"}
)
OKF_LINK_KINDS: Final = frozenset({"triggers", "depends", "publishes", "deploys", "calls", "network"})
OKF_CRITICALITY: Final = range(1, 6)
OKF_RISK_WEIGHT: Final = range(1, 11)

BASE_ENV_VARS: Final = ("PATH", "LANG", "LC_ALL", "TERM", "TMPDIR", "SSL_CERT_FILE")
# Claude Code runs on Bedrock with temporary AWS credentials. No API keys are passed to any agent.
BEDROCK_AGENT: Final = "claude"
BEDROCK_ENV_VARS: Final = (
    "AWS_REGION",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "ANTHROPIC_MODEL",
)
