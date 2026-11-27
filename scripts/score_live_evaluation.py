from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def number(row: dict, name: str, allowed: set[int]) -> int:
    try:
        value = int(row[name])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"Missing numeric judgment {name!r} for {row.get('reader_id')} / {row.get('item_id')}")
    if value not in allowed:
        raise ValueError(f"{name} must be one of {sorted(allowed)}")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description="Score human judgments without using Read2Discover ranking labels.")
    parser.add_argument("run_directory", type=Path, nargs="?", default=Path("evals/runs"))
    args = parser.parse_args()

    method_key_rows = json.loads((args.run_directory / "method_key.json").read_text())
    method_key = {
        (row["scenario_id"], row["goal"]): row["feeds"]
        for row in method_key_rows
    }

    groups: dict[str, list[dict]] = defaultdict(list)
    with (args.run_directory / "item_judgments.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                row["method"] = method_key[(row["scenario_id"], row["goal"])][row["feed_code"].strip().upper()]
            except KeyError:
                raise ValueError("Unknown scenario, goal, or feed_code in item_judgments.csv")
            row["relevance"] = number(row, "relevance_0_2", {0, 1, 2})
            row["goal_fit"] = number(row, "goal_fit_0_2", {0, 1, 2})
            row["useful_new"] = number(row, "useful_new_0_1", {0, 1})
            if not row.get("angle_label", "").strip():
                raise ValueError(f"Add an independent angle_label for {row.get('reader_id')} / {row.get('item_id')}")
            groups[row["method"]].append(row)

    report = {}
    for method, rows in sorted(groups.items()):
        report[method] = {
            "judged_items": len(rows),
            "mean_relevance_0_2": round(sum(row["relevance"] for row in rows) / len(rows), 2),
            "mean_goal_fit_0_2": round(sum(row["goal_fit"] for row in rows) / len(rows), 2),
            "useful_new_rate": round(sum(row["useful_new"] for row in rows) / len(rows), 2),
            "independent_angle_count": len({row["angle_label"].strip().lower() for row in rows}),
        }

    preferences = Counter()
    with (args.run_directory / "feed_preferences.csv").open(newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                method = method_key[(row["scenario_id"], row["goal"])][row["preferred_feed_code"].strip().upper()]
            except KeyError:
                raise ValueError("preferred_feed_code must be A, B, or C for the matching scenario and goal")
            if not row.get("one_item_that_taught_something", "").strip():
                raise ValueError("Each reader must name one item that taught them something new.")
            preferences[method] += 1

    output = {"quality_by_method": report, "reader_preference_votes": dict(preferences)}
    report_path = args.run_directory / "human_evaluation_report.json"
    report_path.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))
    print(f"Saved {report_path}")


if __name__ == "__main__":
    main()
