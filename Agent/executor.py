"""
executor.py
-----------
Executes validated ActionPlan actions against real or mocked systems.
Each action_type maps to a handler function.
Set MOCK_MODE=true in environment to run without live infra.
"""

import os
import json
import logging
from output_parser import ActionPlan, Action

logger = logging.getLogger(__name__)
MOCK_MODE = os.environ.get("MOCK_MODE", "true").lower() == "true"


# ── Dispatcher ────────────────────────────────────────────────────────────────

def execute_plan(plan: ActionPlan) -> list[dict]:
    """
    Execute all actions in an ActionPlan sequentially.

    Returns:
        List of result dicts, one per action.
    """
    results = []
    for action in plan.actions:
        logger.info(f"Executing: {action.action_type} → {action.target}")
        try:
            result = _dispatch(action)
            results.append({"action": action.action_type, "target": action.target,
                            "status": "success", "result": result})
        except Exception as e:
            logger.error(f"Action failed: {e}")
            results.append({"action": action.action_type, "target": action.target,
                            "status": "error", "error": str(e)})
    return results


def _dispatch(action: Action) -> dict:
    handlers = {
        "retry_dag":        _retry_dag,
        "quarantine_table": _quarantine_table,
        "run_dbt_model":    _run_dbt_model,
        "send_alert":       _send_alert,
        "run_query":        _run_query,
        "no_action":        _no_action,
    }
    handler = handlers.get(action.action_type)
    if not handler:
        raise ValueError(f"No handler for action_type: {action.action_type}")
    return handler(action.target, action.parameters)


# ── Action handlers ───────────────────────────────────────────────────────────

def _retry_dag(dag_id: str, params: dict) -> dict:
    if MOCK_MODE:
        return {"mock": True, "dag_id": dag_id, "triggered": True, "run_id": "mock_run_001"}

    import requests  # pip install requests
    url = f"{os.environ['AIRFLOW_BASE_URL']}/api/v1/dags/{dag_id}/dagRuns"
    resp = requests.post(
        url,
        json={"conf": params},
        auth=(os.environ["AIRFLOW_USER"], os.environ["AIRFLOW_PASS"]),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def _quarantine_table(table_name: str, params: dict) -> dict:
    """
    Move table to a quarantine schema in Snowflake.
    In real usage: ALTER TABLE ... RENAME TO quarantine.<table_name>
    """
    if MOCK_MODE:
        return {"mock": True, "table": table_name, "moved_to": f"quarantine.{table_name}",
                "reason": params.get("reason", "unknown")}

    import snowflake.connector  # pip install snowflake-connector-python
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        database=os.environ["SNOWFLAKE_DATABASE"],
    )
    cur = conn.cursor()
    cur.execute(f"ALTER TABLE {table_name} RENAME TO quarantine.{table_name}")
    conn.close()
    return {"table": table_name, "quarantined": True}


def _run_dbt_model(model_name: str, params: dict) -> dict:
    """Trigger a dbt model run via dbt Cloud API or local subprocess."""
    if MOCK_MODE:
        full_refresh = params.get("full_refresh", False)
        return {"mock": True, "model": model_name, "full_refresh": full_refresh,
                "status": "triggered", "estimated_duration_sec": 45}

    import subprocess
    flags = ["--full-refresh"] if params.get("full_refresh") else []
    cmd = ["dbt", "run", "--select", model_name] + flags
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return {"returncode": result.returncode, "stdout": result.stdout[-500:]}


def _send_alert(channel: str, params: dict) -> dict:
    """Send alert to Slack channel."""
    message = params.get("message", "DataOps Agent alert")
    if MOCK_MODE:
        return {"mock": True, "channel": channel, "message": message, "sent": True}

    import requests
    webhook = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook:
        raise EnvironmentError("SLACK_WEBHOOK_URL not set")
    resp = requests.post(webhook, json={"text": f"[DataOps Agent] {message}"}, timeout=5)
    resp.raise_for_status()
    return {"channel": channel, "sent": True}


def _run_query(target: str, params: dict) -> dict:
    """Run an ad-hoc Snowflake query."""
    query = params.get("query", f"SELECT COUNT(*) FROM {target}")
    if MOCK_MODE:
        return {"mock": True, "query": query, "rows_returned": 42, "sample": [{"count": 42}]}

    import snowflake.connector
    conn = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
    )
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchmany(10)
    conn.close()
    return {"rows_returned": len(rows), "sample": rows}


def _no_action(target: str, params: dict) -> dict:
    return {"target": target, "note": "No action required — system within normal parameters."}


# ── Quick test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from output_parser import parse_action_plan

    sample = {
        "reasoning": "DAG failed — retrying per SOP #1.",
        "severity": "high",
        "actions": [
            {"action_type": "retry_dag", "target": "customer_etl", "parameters": {"max_retries": 1}},
            {"action_type": "send_alert", "target": "#data-oncall", "parameters": {"message": "Retrying customer_etl"}},
        ],
    }
    plan = parse_action_plan(sample)
    results = execute_plan(plan)
    print(json.dumps(results, indent=2))
