from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from read2discover.agent import keyword_plan
from read2discover.config import load_local_env, setting
from read2discover.models import InterestPlan
from read2discover.pipeline import DiscoveryPipeline, PipelineResult


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCENARIOS = ROOT / "evals" / "live_scenarios.json"
DEFAULT_OUTPUT = ROOT / "evals" / "runs"


def title_plan(reading: str, title: str, goal: str) -> InterestPlan:
    base = keyword_plan(reading, goal)
    return InterestPlan(
        summary=f'Direct title-search baseline for “{title}”.',
        topics=base.topics,
        youtube_query=title,
        hacker_news_query=title,
        subtopics=base.subtopics,
        used_llm=False,
        learning_goal=goal,
        planning_method="title",
        anchor_terms=base.anchor_terms,
    )


def serialize_result(result: PipelineResult) -> dict:
    return {
        "plan": asdict(result.plan),
        "source_counts": result.source_counts,
        "source_modes": result.source_modes,
        "retry_used": result.retry_used,
        "retry_sources": list(result.retry_sources),
        "warnings": result.warnings,
        "recommendations": [asdict(item) for item in result.recommendations],
    }


def item_id(url: str) -> str:
    return sha256(url.encode()).hexdigest()[:12]


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect real Read2Discover outputs for independent human evaluation.")
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--readers", type=int, default=2)
    args = parser.parse_args()

    load_local_env()
    if not setting("PARLEY_API_KEY"):
        raise SystemExit("PARLEY_API_KEY is required so the model-assisted condition is genuinely model-assisted.")
    if not setting("YOUTUBE_API_KEY"):
        raise SystemExit("YOUTUBE_API_KEY is required so this quality evaluation uses live, not demo, results.")

    scenarios = json.loads(args.scenarios.read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    collected: list[dict] = []

    for scenario in scenarios:
        for goal in scenario["goals"]:
            model_result = DiscoveryPipeline(True).discover(scenario["reading"], goal)
            if not model_result.plan.used_llm:
                raise SystemExit(
                    f"Model planning fell back for {scenario['id']!r}. Stop and fix the API call before comparing methods."
                )
            keyword_result = DiscoveryPipeline(False).discover(scenario["reading"], goal)
            direct_result = DiscoveryPipeline(False).discover_from_plan(
                scenario["reading"], title_plan(scenario["reading"], scenario["title"], goal)
            )
            for method, result in (
                ("model_assisted", model_result),
                ("keyword", keyword_result),
                ("title_search", direct_result),
            ):
                if result.source_modes.get("YouTube") != "live":
                    raise SystemExit(f"YouTube was not live for {scenario['id']} / {method}; results were not saved.")
                collected.append({
                    "scenario_id": scenario["id"],
                    "title": scenario["title"],
                    "goal": goal,
                    "method": method,
                    "result": serialize_result(result),
                })

    results_path = args.output / "live_results.json"
    results_path.write_text(json.dumps(collected, indent=2, ensure_ascii=False) + "\n")

    method_key = []
    method_lookup = {}
    methods = ["model_assisted", "keyword", "title_search"]
    for scenario in scenarios:
        for goal in scenario["goals"]:
            shift = int(sha256(f"{scenario['id']}|{goal}".encode()).hexdigest(), 16) % len(methods)
            rotated = methods[shift:] + methods[:shift]
            feeds = dict(zip(("A", "B", "C"), rotated))
            method_key.append({"scenario_id": scenario["id"], "goal": goal, "feeds": feeds})
            method_lookup[(scenario["id"], goal)] = {method: code for code, method in feeds.items()}
    (args.output / "method_key.json").write_text(json.dumps(method_key, indent=2) + "\n")

    judgment_fields = [
        "reader_id", "scenario_id", "goal", "feed_code", "rank", "item_id", "title", "source", "url",
        "relevance_0_2", "goal_fit_0_2", "useful_new_0_1", "angle_label",
    ]
    with (args.output / "item_judgments.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=judgment_fields)
        writer.writeheader()
        for reader_number in range(1, args.readers + 1):
            for run in collected:
                for rank_number, item in enumerate(run["result"]["recommendations"], 1):
                    writer.writerow({
                        "reader_id": f"reader_{reader_number}",
                        "scenario_id": run["scenario_id"],
                        "goal": run["goal"],
                        "feed_code": method_lookup[(run["scenario_id"], run["goal"])][run["method"]],
                        "rank": rank_number,
                        "item_id": item_id(item["url"]),
                        "title": item["title"],
                        "source": item["source"],
                        "url": item["url"],
                    })

    preference_fields = ["reader_id", "scenario_id", "goal", "preferred_feed_code", "one_item_that_taught_something"]
    with (args.output / "feed_preferences.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=preference_fields)
        writer.writeheader()
        for reader_number in range(1, args.readers + 1):
            for scenario in scenarios:
                for goal in scenario["goals"]:
                    writer.writerow({"reader_id": f"reader_{reader_number}", "scenario_id": scenario["id"], "goal": goal})

    print(f"Saved real retrieved results to {results_path}")
    print("Have readers fill the CSV files using blind feed codes A/B/C; keep method_key.json hidden until judging is complete.")


if __name__ == "__main__":
    main()
