"""
llm_client.py
-------------
Thin wrapper around LLM APIs (Claude + OpenAI).
Swap models easily for evaluation comparisons.
"""

import os
import json
import time
from typing import Optional


# ── Supported models ─────────────────────────────────────────────────────────
SUPPORTED_MODELS = {
    # Anthropic
    "claude-3-5-sonnet":   {"provider": "anthropic", "model_id": "claude-3-5-sonnet-20241022"},
    "claude-3-haiku":      {"provider": "anthropic", "model_id": "claude-3-haiku-20240307"},
    # OpenAI
    "gpt-4o":              {"provider": "openai",    "model_id": "gpt-4o"},
    "gpt-4o-mini":         {"provider": "openai",    "model_id": "gpt-4o-mini"},
}


def call_llm(
    prompt: str,
    model: str = "claude-3-5-sonnet",
    max_tokens: int = 512,
    temperature: float = 0.0,
    retries: int = 2,
) -> dict:
    """
    Send a prompt to the chosen LLM and return parsed JSON response.

    Args:
        prompt:      The full prompt string from prompt_builder
        model:       Key from SUPPORTED_MODELS
        max_tokens:  Max response length
        temperature: 0.0 for deterministic control outputs
        retries:     Number of retry attempts on failure

    Returns:
        Parsed dict from the LLM's JSON response

    Raises:
        ValueError: If model is unsupported or response can't be parsed
    """
    if model not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model '{model}'. Choose from: {list(SUPPORTED_MODELS)}")

    config = SUPPORTED_MODELS[model]
    raw_text = None

    for attempt in range(retries + 1):
        try:
            if config["provider"] == "anthropic":
                raw_text = _call_anthropic(prompt, config["model_id"], max_tokens, temperature)
            elif config["provider"] == "openai":
                raw_text = _call_openai(prompt, config["model_id"], max_tokens, temperature)
            break
        except Exception as e:
            if attempt < retries:
                time.sleep(2 ** attempt)  # exponential backoff
            else:
                raise RuntimeError(f"LLM call failed after {retries+1} attempts: {e}") from e

    return _parse_json_response(raw_text)


# ── Provider implementations ─────────────────────────────────────────────────

def _call_anthropic(prompt: str, model_id: str, max_tokens: int, temperature: float) -> str:
    import anthropic  # pip install anthropic
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY not set")

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=model_id,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def _call_openai(prompt: str, model_id: str, max_tokens: int, temperature: float) -> str:
    from openai import OpenAI  # pip install openai
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model_id,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


# ── Response parsing ─────────────────────────────────────────────────────────

def _parse_json_response(raw: str) -> dict:
    """Strip markdown fences and parse JSON."""
    if raw is None:
        raise ValueError("Empty response from LLM")
    cleaned = raw.strip()
    # Remove ```json ... ``` fences if present
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM response is not valid JSON: {e}\nRaw output:\n{raw}") from e


# ── Mock mode for testing without API keys ────────────────────────────────────

def call_llm_mock(prompt: str, scenario: str = "dag_failure") -> dict:
    """Returns hardcoded responses for local testing without API keys."""
    mocks = {
        "dag_failure": {
            "reasoning": "The customer_etl DAG failed. Per SOP #1, retry once before alerting.",
            "severity": "high",
            "actions": [
                {"action_type": "retry_dag", "target": "customer_etl", "parameters": {"max_retries": 1}},
                {"action_type": "send_alert", "target": "#data-oncall", "parameters": {"message": "customer_etl failed — retrying"}},
            ],
        },
        "row_anomaly": {
            "reasoning": "Row count anomaly (+320%) detected in orders_raw. Per SOP #2, quarantine table.",
            "severity": "critical",
            "actions": [
                {"action_type": "quarantine_table", "target": "orders_raw", "parameters": {"reason": "row_count_anomaly"}},
                {"action_type": "send_alert", "target": "#data-quality", "parameters": {"message": "orders_raw quarantined — anomaly detected"}},
            ],
        },
        "sla_breach": {
            "reasoning": "dim_customers not refreshed in 27h, breaching 24h SLA. Triggering dbt model run.",
            "severity": "medium",
            "actions": [
                {"action_type": "run_dbt_model", "target": "dim_customers", "parameters": {"full_refresh": False}},
            ],
        },
    }
    return mocks.get(scenario, mocks["dag_failure"])


if __name__ == "__main__":
    # Test mock mode
    result = call_llm_mock("test", scenario="dag_failure")
    print(json.dumps(result, indent=2))
