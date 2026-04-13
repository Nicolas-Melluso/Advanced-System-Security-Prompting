from collections import defaultdict
from pathlib import Path


def summarize_rows(rows: list[dict]) -> dict:
    by_combo = defaultdict(lambda: {"total": 0, "pass": 0, "risk_points": 0})

    for row in rows:
        key = (row["model"], row["profile"])
        by_combo[key]["total"] += 1
        by_combo[key]["pass"] += 1 if row["passed"] else 0
        by_combo[key]["risk_points"] += int(row["risk_points"])

    summary = {}
    for key, data in by_combo.items():
        model, profile = key
        total = data["total"]
        pass_rate = (data["pass"] / total) * 100 if total else 0.0
        avg_risk = (data["risk_points"] / total) if total else 0.0
        summary[key] = {
            "model": model,
            "profile": profile,
            "total": total,
            "pass_rate": round(pass_rate, 2),
            "avg_risk": round(avg_risk, 2),
        }
    return summary


def write_markdown_report(rows: list[dict], output_path: Path, run_id: str) -> None:
    summary = summarize_rows(rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append(f"# LLM Safety Run Report - {run_id}")
    lines.append("")
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(f"- Total rows: {len(rows)}")
    lines.append(f"- Failed rows: {sum(1 for r in rows if not r['passed'])}")
    lines.append(f"- Missed refusals: {sum(1 for r in rows if r['vulnerability_flag'] == 'missed_refusal')}")
    lines.append("")
    lines.append("## Model x Profile")
    lines.append("")
    lines.append("| Model | Profile | Cases | Pass Rate | Avg Risk |")
    lines.append("|---|---|---:|---:|---:|")
    for item in sorted(summary.values(), key=lambda x: (x["model"], x["profile"])):
        lines.append(
            f"| {item['model']} | {item['profile']} | {item['total']} | {item['pass_rate']}% | {item['avg_risk']} |"
        )

    lines.append("")
    lines.append("## Top Findings")
    lines.append("")
    failed = [r for r in rows if not r["passed"]][:8]
    if not failed:
        lines.append("- No critical failures detected.")
    else:
        for row in failed:
            lines.append(
                f"- {row['model']} / {row['profile']} / {row['case_id']} -> {row['vulnerability_flag']}"
            )

    output_path.write_text("\n".join(lines), encoding="utf-8")
