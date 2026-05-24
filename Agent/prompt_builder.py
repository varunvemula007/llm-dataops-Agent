"""
prompt_builder.py
-----------------
Builds structured prompts for the LLM agent.
System state + SOPs + incoming event → final prompt string.
"""

import yaml
from datetime import datetime, timezone


def load_sop_rules(path: str = "config/sop_rules.yaml") -> list[dict]:
    """Load Standard Operating Procedures from YAML config."""
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    return data.get("rules", [])


def format_system_state(state: dict) -> str:
    """
    Convert a system state dict into a readable block.

    Args:
        state: dict with pipeline/table/dag status info

    Returns:
        Formatted multi-line string
    """
    lines = ["SYSTEM STATE:"]
    for key, val in state.items():
        lines.append(f"  - {key}: {val}")
    return "\n".join(lines)


def format_sop_rules(rules: list[dict]) -> str:
    """Format SOPs as a numbered list."""
    lines = ["STANDARD OPERATING PROCEDURES (SOPs):"]
    for i, rule in enumerate(rules, 1):
        lines.append(f"  {i}. {rule['description']}")
    return "\n".join(lines)


def build_prompt(event: str, system_state: dict, sop_path: str = "config/sop_rules.yaml") -> str:
    """
    Build the full LLM prompt.

    Args:
        event:        Natural language event / user command
        system_state: Current state of all monitored pipelines/tables
        sop_path:     Path to the YAML rules file

    Returns:
        Complete prompt string ready to send to the LLM
    """
    rules = load_sop_rules(sop_path)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    prompt = f"""You are an intelligent DataOps agent responsible for monitoring and controlling data pipelines.
You interpret events and system state, apply SOPs, and generate precise JSON action plans.

--- CONTEXT (as of {timestamp}) ---

{format_system_state(system_state)}

{format_sop_rules(rules)}

--- EVENT ---
"{event}"

--- TASK ---
Analyze the event in the context of the system state and SOPs.
Respond ONLY with a valid JSON object in this exact format:

{{
  "reasoning": "<brief explanation of why this action is taken>",
  "severity": "low | medium | high | critical",
  "actions": [
    {{
      "action_type": "<retry_dag | quarantine_table | run_dbt_model | send_alert | run_query | no_action>",
      "target": "<dag_id or table_name or model_name or alert_channel>",
      "parameters": {{}}
    }}
  ]
}}

Respond with JSON only. No markdown, no explanation outside the JSON.
"""
    return prompt


# ── Quick test ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    sample_state = {
        "Airflow DAG 'customer_etl'": "FAILED at 03:00 UTC",
        "Snowflake table 'orders_raw'": "row count +320% vs baseline",
        "dbt model 'dim_customers'": "last refresh 27h ago (SLA=24h)",
        "dbt model 'fct_revenue'": "up to date",
    }
    event = "The orders pipeline failed and the customer dashboard is showing stale data"
    prompt = build_prompt(event, sample_state)
    print(prompt)
