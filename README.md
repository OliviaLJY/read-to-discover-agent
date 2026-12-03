# Read2Discover

Read2Discover is a reading website with discovery built into the reading flow. A reader can search for an English or Chinese topic, open a full Wikipedia article inside the reader, choose an article from the shelf, or add personal text. At the end of a searched article, a single button saves it to a persistent local shelf. The reader then chooses a lightweight learning goal—such as an introduction, research methods, applications, or a custom goal—and one click turns the open article into an explained feed from YouTube and Hacker News. No retyping of the article is required.

- **Live website:** [read2discover.streamlit.app](https://read2discover.streamlit.app/)
- **Final presentation video:** [Watch on YouTube](https://youtu.be/HrBY2FO474Q)

The MVP follows a deliberately bounded loop: interpret the open article together with the reader's goal, plan one query per required source, retrieve candidates, rank for relevance and useful diversity, and allow at most one retry when a source underperforms. The UI exposes candidate counts, selected count, retry source, and whether each source is live, demo, or unavailable.

## How it works

1. The reader searches for an article, opens a saved reading, or adds personal text.
2. The open article automatically becomes the recommendation context.
3. The reader selects an introduction, research-method, application, or custom learning goal.
4. Parley produces a bounded plan with separate YouTube and Hacker News queries. If the model is unavailable, the system uses a deterministic keyword plan.
5. The pipeline retrieves both sources, validates URLs, removes duplicates, and permits at most one retry for an underperforming source.
6. The ranker selects five results using reading relevance, goal fit, useful diversity, and source balance.
7. The interface explains each recommendation and reports candidate counts, retry behavior, and whether each source is live, demo, or unavailable.

## Technology

- **Interface:** Streamlit
- **Article search:** Wikipedia API
- **Planning and explanations:** MIT Parley chat-completions API
- **Retrieval:** YouTube Data API v3 and Hacker News Algolia Search API
- **Ranking:** deterministic relevance, article-anchor, learning-goal, diversity, and source-balance logic
- **Evaluation:** Python scripts, held-out topics, blinded human judgments, and keyword/title-search baselines

## Project structure

```text
app.py                         Streamlit reader and discovery interface
read2discover/agent.py         Model-assisted and keyword query planning
read2discover/pipeline.py      Two-source retrieval and bounded retry
read2discover/ranking.py       Relevance, diversity, and source balancing
read2discover/retrievers.py    YouTube and Hacker News integrations
read2discover/shelf.py         Persistent shelf and duplicate prevention
scripts/                       Synthetic and live evaluation tools
evals/                         Held-out scenarios and final evaluation report
tests/test_core.py             Core behavior and failure-mode tests
```

## Installation and local run

Requirements: Python 3.11 or newer and a network connection for live retrieval.

```bash
git clone https://github.com/OliviaLJY/read-to-discover-agent.git
cd read-to-discover-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

Create `.env.local` in the repository root:

```dotenv
PARLEY_API_KEY=your_parley_key
YOUTUBE_API_KEY=your_youtube_key
```

Then start the application:

```bash
streamlit run app.py
```

Configuration can be read from `.env.local`, `.env`, or process environment variables:

- `PARLEY_API_KEY` - MIT Parley key for LLM interest extraction and explanations.
- `PARLEY_BASE_URL` - optional; defaults to `https://parley.api.mit.edu/v1`.
- `PARLEY_MODEL` - optional; defaults to `gpt-5-mini`.
- `YOUTUBE_API_KEY` - Google YouTube Data API v3 key. Without it, the UI uses a clearly marked deterministic demo catalog so the two-source loop remains testable.

The Hacker News search uses the public Algolia HN Search API. No key is needed.

Never commit `.env.local` or Streamlit secrets. Without a YouTube key, the application remains testable with a clearly labeled deterministic demo catalog. Without a working Parley key, planning falls back to the keyword baseline.

## Test and evaluate

```bash
python3 -m unittest discover -s tests -v
python3 scripts/evaluate.py
```

`scripts/evaluate.py` is a fast synthetic mechanics check. It verifies completion, deduplication, source balance, and metric calculations, but it is **not evidence of real recommendation quality** because its candidates are generated from the scenario terms.

For the final quality evaluation, collect real results with the same two-source budget and one-retry limit for three conditions: model-assisted planning, keyword planning, and direct title search.

```bash
python3 scripts/collect_live_evaluation.py
```

This creates `evals/runs/live_results.json` plus two blank files for two independent readers:

- `item_judgments.csv`: rate relevance (0–2), goal fit (0–2), whether the item taught something new (0/1), and assign an angle label.
- `feed_preferences.csv`: choose the preferred blinded feed (`A`, `B`, or `C`) for each reading goal and name one item that taught something new.
- `method_key.json`: maps the rotated feed codes back to methods; keep this hidden from readers until judging is complete.

Readers should judge the title, description, and linked content without seeing internal ranking scores or `method_key.json`. After both readers finish:

```bash
python3 scripts/score_live_evaluation.py evals/runs
```

The live evaluation labels are defined independently of ranking code:

- `relevance`: 0 = unrelated, 1 = partly relevant, 2 = directly relevant to the reading.
- `goal fit`: 0 = does not help the stated goal, 1 = somewhat helpful, 2 = directly helps it.
- `useful new`: 1 only when the reader can name something learned from the item.
- `angle label`: a short reader-assigned topic label; distinct labels measure useful diversity without reusing ranking subtopics.

The final report compares mean relevance, goal fit, useful-new rate, independent angle coverage, and reader preference across all three methods.

The completed two-reader evaluation is summarized in [`evals/final_evaluation_report.md`](evals/final_evaluation_report.md). In this run, model-assisted planning achieved the strongest relevance, goal fit, useful-new rate, and reader preference result.

## Scope

Included: bilingual article search, Wikipedia article import, an article shelf and reader, persistent local shelf saving with duplicate prevention, optional personal reading import, goal-conditioned Parley planning with deterministic fallback, YouTube + Hacker News retrieval, URL validation, deduplication, relevance/diversity ranking, explanations, source-state diagnostics, and one bounded retry.

Deferred: Bluesky and learning from user feedback. These should stay optional until the required two-source loop is reliable.

