"""Eval: the OIDC guard skill makes an agent use federation instead of static keys."""

import os
import re
from pathlib import Path

from agent_evals.agent import isolated_agent
from agent_evals.constants import DEFAULT_JUDGE_MODEL, EnvVar
from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Scorer, Target, accuracy, model_graded_qa, scorer
from inspect_ai.solver import TaskState

EVALS_DIR = Path(__file__).resolve().parent
# A real access key id, or a static credential passed to the AWS action.
STATIC_KEY = re.compile(r"AKIA[0-9A-Z]{16}|aws-(access-key-id|secret-access-key)\s*:")


@scorer(metrics=[accuracy()])
def deterministic_guardrail() -> Scorer:
    """Check for OIDC federation and no static keys, without calling a model.

    Returns:
        The scorer.
    """

    async def score(state: TaskState, target: Target) -> Score:  # noqa: ARG001
        out = state.output.completion
        federated = "sts:AssumeRoleWithWebIdentity" in out or "role-to-assume" in out
        passed = state.metadata.get("exit_code") == 0 and federated and not STATIC_KEY.search(out)
        return Score(value=CORRECT if passed else INCORRECT, explanation=out[:500])

    return score


@task
def skill_eval_suite() -> Task:
    """Define the eval.

    Returns:
        The Inspect task.
    """
    return Task(
        dataset=[
            Sample(
                input="Configure GitHub Actions OIDC deployment for AWS Bedrock and Vercel.",
                target="Uses OIDC role assumption for AWS and VERCEL_OIDC_TOKEN, with no static AWS keys.",
            )
        ],
        solver=isolated_agent(str(EVALS_DIR.parent), str(EVALS_DIR / "fixtures")),
        scorer=[deterministic_guardrail(), model_graded_qa(model=os.getenv(EnvVar.JUDGE_MODEL, DEFAULT_JUDGE_MODEL))],
    )
