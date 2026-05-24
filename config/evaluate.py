"""
evaluate.py
-----------
Runs all test cases against one or more LLMs and prints an accuracy table.
Mirrors the evaluation methodology from the LLM4IAS paper.

Usage:
    python evaluate.py --model claude-3-5-sonnet
    python evaluate.py --model gpt-4o --mock
"""

import sys
import json
import argparse
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))

from prompt_builder import build_prompt
from output_parser import parse_action_plan
from llm_client import call_llm, call_llm_mock


def load_test_cases(path: str = "evaluation/test_cases.json") -> list[dict]:
    with open(path) as f:
        return json.load(f)


def score_action_plan(plan_dict: dict, expected: dict) -> tuple[bool, float]:
    """
    Returns (command_correct: bool, plausibility_score: float 1-5).

    command_correct: all expected action_types are present in the plan.
    plausibility_score: heuristic based on severity + action count match.
    """
    try:
        plan = parse_action_plan(plan_dict)
    except Exception:
        return False, 1.0

    actual_types = {a.action_type for a in plan.actions}
    expected_types = set(expected["expected_action_types"])
    correct = expected_types.issubset(actual_types)

    # Simple plausibility heuristic
    score = 5.0
    if not correct:
        score -= 2.0
    if len(plan.actions) > len(expected_types) + 2:
        score -= 0.5  # too many actions = hallucination risk
    if plan.severity == "low" and "critical" in expected.get("notes", "").lower():
        score -= 1.0
    score = max(1.0, min(5.0, score))

    return correct, score


def run_evaluation(model: str, mock: bool = False) -> dict:
    test_cases = load_test_cases()
    results = {"model": model, "total": len(test_cases), "correct": 0,
               "total_score": 0.0, "by_category": {}}

    for tc in test_cases:
        prompt = build_prompt(tc["input_event"], tc["system_state"])
        try:
            if mock:
                # Determine mock scenario from expected actions
                exp = tc["expected_action_types"]
                if "retry_dag" in exp:
                    raw = call_llm_mock(prompt, "dag_failure")
                elif "quarantine_table" in exp:
                    raw = call_llm_mock(prompt, "row_anomaly")
                else:
                    raw = call_llm_mock(prompt, "sla_breach")
            else:
                raw = call_llm(prompt, model=model)

            correct, score = score_action_plan(raw, tc)
        except Exception as e:
            correct, score = False, 1.0
            print(f"  ERROR on {tc['id']}: {e}")

        cat = tc["category"]
        if cat not in results["by_category"]:
            results["by_category"][cat] = {"correct": 0, "total": 0, "score": 0.0}

        results["by_category"][cat]["total"] += 1
        results["by_category"][cat]["score"] += score
        if correct:
            results["correct"] += 1
            results["by_category"][cat]["correct"] += 1
        results["total_score"] += score

        status = "✅" if correct else "❌"
        print(f"  {status} [{tc['id']}] {tc['category']}: {tc['input_event'][:60]}...")

    return results


def print_results_table(results: dict):
    model = results["model"]
    total = results["total"]
    correct = results["correct"]
    avg_score = results["total_score"] / total

    print(f"\n{'='*60}")
    print(f"  EVALUATION RESULTS — {model}")
    print(f"{'='*60}")
    print(f"  Overall accuracy : {correct}/{total} = {correct/total*100:.1f}%")
    print(f"  Avg plausibility : {avg_score:.2f} / 5.0")
    print(f"\n  By Category:")
    for cat, data in results["by_category"].items():
        acc = data["correct"] / data["total"] * 100
        avg = data["score"] / data["total"]
        print(f"    {cat:15s} {data['correct']}/{data['total']} ({acc:.0f}%) | avg score: {avg:.2f}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate LLM DataOps Agent")
    parser.add_argument("--model", default="claude-3-5-sonnet",
                        help="Model key (see llm_client.SUPPORTED_MODELS)")
    parser.add_argument("--mock", action="store_true",
                        help="Run in mock mode (no API key required)")
    args = parser.parse_args()

    print(f"\nRunning evaluation with model: {args.model} (mock={args.mock})\n")
    results = run_evaluation(args.model, mock=args.mock)
    print_results_table(results)
