"""
output_parser.py
----------------
Validates and normalises the JSON action plan returned by the LLM
into a structured ActionPlan object before execution.
"""

from dataclasses import dataclass, field
from typing import Any


# ── Allowed action types ──────────────────────────────────────────────────────
VALID_ACTION_TYPES = {
    "retry_dag",
    "quarantine_table",
    "run_dbt_model",
    "send_alert",
    "run_query",
    "no_action",
}

VALID_SEVERITIES = {"low", "medium", "high", "critical"}


# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class Action:
    action_type: str
    target: str
    parameters: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.action_type not in VALID_ACTION_TYPES:
            raise ValueError(
                f"Unknown action_type '{self.action_type}'. "
                f"Valid types: {VALID_ACTION_TYPES}"
            )
        if not self.target:
            raise ValueError("Action 'target' cannot be empty.")


@dataclass
class ActionPlan:
    reasoning: str
    severity: str
    actions: list[Action]

    def __post_init__(self):
        if self.severity not in VALID_SEVERITIES:
            raise ValueError(
                f"Unknown severity '{self.severity}'. "
                f"Valid levels: {VALID_SEVERITIES}"
            )
        if not self.actions:
            raise ValueError("ActionPlan must contain at least one action.")

    def is_critical(self) -> bool:
        return self.severity == "critical"

    def summary(self) -> str:
        action_summary = ", ".join(
            f"{a.action_type}({a.target})" for a in self.actions
        )
        return f"[{self.severity.upper()}] {action_summary} — {self.reasoning}"


# ── Parser ────────────────────────────────────────────────────────────────────

def parse_action_plan(raw: dict) -> ActionPlan:
    """
    Validate and parse the LLM's raw dict into an ActionPlan.

    Args:
        raw: Parsed JSON dict from llm_client.call_llm()

    Returns:
        Validated ActionPlan instance

    Raises:
        ValueError: On missing fields or invalid values
    """
    required_keys = {"reasoning", "severity", "actions"}
    missing = required_keys - raw.keys()
    if missing:
        raise ValueError(f"LLM response missing required keys: {missing}")

    actions = []
    for i, act in enumerate(raw["actions"]):
        action_required = {"action_type", "target"}
        act_missing = action_required - act.keys()
        if act_missing:
            raise ValueError(f"Action #{i} missing keys: {act_missing}")
        actions.append(
            Action(
                action_type=act["action_type"],
                target=act["target"],
                parameters=act.get("parameters", {}),
            )
        )

    return ActionPlan(
        reasoning=raw["reasoning"],
        severity=raw["severity"],
        actions=actions,
    )


# ── Quick test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    sample = {
        "reasoning": "DAG failed — retrying per SOP #1.",
        "severity": "high",
        "actions": [
            {"action_type": "retry_dag", "target": "customer_etl", "parameters": {"max_retries": 1}},
            {"action_type": "send_alert", "target": "#data-oncall", "parameters": {}},
        ],
    }
    plan = parse_action_plan(sample)
    print(plan.summary())
    print("Critical?", plan.is_critical())
