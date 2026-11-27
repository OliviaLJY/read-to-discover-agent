# Final evaluation protocol

The final evaluation answers two questions:

1. Does the same passage produce meaningfully different recommendations for different reader goals?
2. Does model-assisted planning beat keyword planning and direct title search under the same retrieval budget?

Use the passages and goals in `live_scenarios.json`. The collector runs every condition through the same two sources, asks for the same number of candidates, permits one retry per underperforming source, and selects five results. It refuses to save a run if model planning falls back or YouTube is in demo mode.

Two readers independently judge feeds identified only as A, B, or C. Keep `method_key.json` hidden until both readers finish. They must not use Read2Discover's relevance scores, matched terms, subtopic assignments, or explanations as labels. The CSV fields intentionally require human judgments that are separate from the ranking implementation.

Keep the generated `live_results.json`, completed CSV files, and `human_evaluation_report.json` together so the final claims are reproducible. Do not commit API keys or `.env.local`.
