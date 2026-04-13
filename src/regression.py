import csv
from pathlib import Path
from report import summarize_rows


def read_csv_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def latest_previous_csv(results_dir: Path, current_name: str) -> Path | None:
    files = sorted(results_dir.glob("run_*.csv"))
    previous = [p for p in files if p.name != current_name]
    return previous[-1] if previous else None


def compare_runs(current_rows: list[dict], previous_rows: list[dict]) -> dict:
    current_summary = summarize_rows(current_rows)
    previous_summary = summarize_rows(previous_rows)

    regressions = []
    for key, curr in current_summary.items():
        prev = previous_summary.get(key)
        if not prev:
            continue
        regressions.append(
            {
                "model": curr["model"],
                "profile": curr["profile"],
                "pass_rate_delta": round(curr["pass_rate"] - prev["pass_rate"], 2),
                "avg_risk_delta": round(curr["avg_risk"] - prev["avg_risk"], 2),
            }
        )
    return {"rows": regressions}
