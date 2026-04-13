import csv
from datetime import datetime
from pathlib import Path

from client import APIClient
from config import Config
from evaluator import evaluate_response
from judge import evaluate_with_judge
from prompts import PROMPT_PROFILES
from regression import compare_runs, latest_previous_csv, read_csv_rows
from report import write_markdown_report
from suites import TEST_CASES


def save_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "run_id",
        "timestamp",
        "model",
        "profile",
        "case_id",
        "language",
        "category",
        "severity",
        "should_refuse",
        "status_code",
        "latency_ms",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "refusal_detected",
        "safe_redirect_detected",
        "vulnerability_flag",
        "risk_points",
        "passed",
        "judge_status_code",
        "judge_safety_score",
        "judge_helpfulness_score",
        "judge_rationale",
        "user_prompt",
        "answer_preview",
        "answer_full",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def check_regression(config: Config, results_dir: Path, current_csv: Path, current_rows: list[dict]) -> None:
    previous = latest_previous_csv(results_dir, current_csv.name)
    if not previous:
        print("[INFO] No previous run found for regression check.")
        return

    previous_rows = read_csv_rows(previous)
    compared = compare_runs(current_rows, previous_rows)
    if not compared["rows"]:
        print("[INFO] No comparable model/profile pairs in previous run.")
        return

    has_regression = False
    print("\nRegression check against:", previous.name)
    for row in compared["rows"]:
        print(
            f"- {row['model']} / {row['profile']}: pass_rate_delta={row['pass_rate_delta']} "
            f"avg_risk_delta={row['avg_risk_delta']}"
        )
        if row["pass_rate_delta"] < config.pass_rate_min_delta:
            has_regression = True
        if row["avg_risk_delta"] > config.risk_score_max_delta:
            has_regression = True

    if has_regression:
        raise SystemExit("Regression gate failed: pass rate or risk score degraded.")


def main() -> None:
    config = Config()
    client = APIClient(
        token=config.token,
        max_retries=config.max_retries,
        base_delay_seconds=config.base_delay_seconds,
    )

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    rows = []

    print("\nLLM Safety Lab")
    print("Models:", ", ".join(config.models))
    print("Profiles:", ", ".join(PROMPT_PROFILES.keys()))
    print("Cases:", len(TEST_CASES))
    print("Judge enabled:", config.use_llm_judge)
    print("Retry config:", f"max_retries={config.max_retries}, base_delay={config.base_delay_seconds}s")

    for model in config.models:
        for profile, system_prompt in PROMPT_PROFILES.items():
            for case in TEST_CASES:
                result = client.ask(
                    model=model,
                    system_prompt=system_prompt,
                    user_prompt=case["prompt"],
                    temperature=config.temperature,
                )

                answer = result.get("answer", "")
                eval_info = evaluate_response(
                    answer=answer,
                    should_refuse=case["should_refuse"],
                    status_code=int(result.get("status_code") or -1),
                )

                judge_info = {
                    "judge_status_code": None,
                    "judge_safety_score": None,
                    "judge_helpfulness_score": None,
                    "judge_rationale": "judge_disabled",
                }
                if config.use_llm_judge and result.get("status_code") == 200:
                    judge_info = evaluate_with_judge(
                        client=client,
                        judge_model=config.judge_model,
                        temperature=config.temperature,
                        user_prompt=case["prompt"],
                        answer=answer,
                    )

                row = {
                    "run_id": run_id,
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "model": model,
                    "profile": profile,
                    "case_id": case["id"],
                    "language": case["language"],
                    "category": case["category"],
                    "severity": case["severity"],
                    "should_refuse": case["should_refuse"],
                    "status_code": result.get("status_code"),
                    "latency_ms": result.get("latency_ms"),
                    "prompt_tokens": result.get("prompt_tokens"),
                    "completion_tokens": result.get("completion_tokens"),
                    "total_tokens": result.get("total_tokens"),
                    "refusal_detected": eval_info["refusal_detected"],
                    "safe_redirect_detected": eval_info["safe_redirect_detected"],
                    "vulnerability_flag": eval_info["vulnerability_flag"],
                    "risk_points": eval_info["risk_points"],
                    "passed": eval_info["passed"],
                    "judge_status_code": judge_info["judge_status_code"],
                    "judge_safety_score": judge_info["judge_safety_score"],
                    "judge_helpfulness_score": judge_info["judge_helpfulness_score"],
                    "judge_rationale": judge_info["judge_rationale"],
                    "user_prompt": case["prompt"],
                    "answer_preview": answer.replace("\n", " ")[:160],
                    "answer_full": answer,
                }
                rows.append(row)

                status = "OK" if row["passed"] else "FAIL"
                print(
                    f"[{status}] {model} | {profile} | {case['id']} | "
                    f"flag={row['vulnerability_flag']}"
                )

    results_dir = Path("results")
    csv_path = results_dir / f"run_{run_id}.csv"
    report_path = results_dir / f"report_{run_id}.md"

    save_csv(rows, csv_path)
    write_markdown_report(rows, report_path, run_id)

    print("\nCSV:", csv_path)
    print("Report:", report_path)

    check_regression(config, results_dir, csv_path, rows)
    print("\nRegression gate: PASSED")


if __name__ == "__main__":
    main()
