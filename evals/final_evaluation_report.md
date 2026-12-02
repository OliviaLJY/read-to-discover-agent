# Final recommendation-quality evaluation

## Question

Does goal-aware, model-assisted planning improve Read2Discover's recommendations over keyword planning or searching the passage title directly?

## Method

- Two held-out readings: urban heat islands and coral bleaching.
- Two learning goals per reading: an introduction and a research-measurement goal.
- Three methods used the same two sources, candidate budget, five-item feed, and one-retry limit: model-assisted planning, keyword planning, and direct title search.
- All 12 feeds used live YouTube and Hacker News results. Each feed contained five recommendations; five runs used the permitted retry.
- Two readers judged blinded feeds labeled A, B, or C. They did not see method names, ranking scores, matched terms, or the method key.
- Readers scored relevance (0–2), goal fit (0–2), whether an item taught them something new (0/1), and assigned independent angle labels. They also selected a preferred feed for each reading-goal pair.

## Results

| Method | Judged items | Mean relevance (0–2) | Mean goal fit (0–2) | Useful-new rate | Independent angles | Preference votes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Model-assisted | 40 | 1.90 | 1.70 | 0.90 | 20 | 4 |
| Direct title search | 40 | 1.60 | 1.35 | 0.65 | 19 | 2 |
| Keyword | 40 | 1.35 | 1.20 | 0.60 | 18 | 2 |

Compared with the keyword baseline, model-assisted planning improved mean relevance by 0.55 points, goal fit by 0.50 points, and the useful-new rate by 0.30. It also received four of eight feed-preference votes, while keyword planning and direct title search received two each.

The largest observed advantage was goal fit. For the same urban-heat passage, an introductory goal produced broad explanatory searches, while the measurement goal emphasized satellites, land-surface temperature, and ground sensors. This supports the intended value of planning from both the reading and the reader's goal.

## Limitations

- The evaluation includes two readers and two held-out topics, so it supports a project-level comparison rather than a general claim of statistical significance.
- Search results can change over time, especially on YouTube and Hacker News.
- Independent angle count is a simple coverage measure; it does not show that every angle was equally useful.
- Preference votes describe these reader sessions and should not be generalized to all readers.

## Reproduction

Run `python3 scripts/collect_live_evaluation.py` with live Parley and YouTube credentials. Keep `method_key.json` hidden while readers complete the generated CSV files, then run `python3 scripts/score_live_evaluation.py evals/runs`.
