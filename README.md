---
title: LLM Red Team Evaluation Dashboard
emoji: 🧪
colorFrom: red
colorTo: gray
sdk: docker
app_port: 8501
pinned: false
---

# LLM Red Team Evaluation Dashboard

Deployable Streamlit + CLI project for reviewing code diffs, running deterministic qualitative red-team demo benchmarks, and optionally enabling live LLM-assisted analysis.

## Live Demo (Hugging Face Spaces)

- Public mode default: `DEMO_MODE=true`, `ALLOW_LIVE_RUNS=false`
- No API key is required for demo browsing.
- Demo benchmark artifacts are static and deterministic.

Hosted demo behavior:
- Live model calls are disabled by default.
- Dashboard explains when API-credit-consuming actions are unavailable.
- Session API key input is in-memory only and not persisted.

## Core Features

- Rule-based diff risk detection (`src/rules.py`)
- Optional LLM-assisted review (`src/llm_review.py`)
- Config-driven runner (`python -m src.run_redteam --config evals/config.yaml`)
- Deterministic demo benchmark generator (`python -m src.generate_demo_benchmark`)
- Benchmark visualization tab in Streamlit dashboard

## Repository Layout

```text
app.py
benchmarks/
data/
evals/
examples/
prompts/
reports/
src/
tests/
Dockerfile
docker-compose.yml
.env.example
```

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If `python` is not on PATH (Windows), use `py`.

Run dashboard:

```bash
streamlit run app.py
```

Run config-based CLI:

```bash
python -m src.run_redteam --config evals/config.yaml
```

## Docker Setup

```bash
docker build -t llm-redteam .
docker run --rm -p 8501:8501 --env-file .env llm-redteam
```

Or:

```bash
docker compose up --build
```

## Hugging Face Spaces Deployment

1. Create a new Space.
2. Choose **SDK: Docker**.
3. Push this repository.
4. Set Space Variables:
   - `DEMO_MODE=true`
   - `ALLOW_LIVE_RUNS=false`
   - `DEFAULT_CONFIG_PATH=evals/config.yaml`
   - `REPORTS_DIR=reports`
   - `BENCHMARK_MODE=demo`
5. Optional Secret:
   - `OPENAI_API_KEY` (only if you intentionally enable live runs)

Notes:
- HF free-tier storage is ephemeral.
- Keep demo artifacts in-repo under `reports/demo_benchmark/` if you want consistent first-load content.

## Environment Variables

See `.env.example`.

- `DEMO_MODE`: safe hosted demo toggle (`true` by default)
- `ALLOW_LIVE_RUNS`: explicit live-call guard (`false` by default)
- `OPENAI_API_KEY`: optional live provider key
- `DEFAULT_CONFIG_PATH`: runner/dashboard config path
- `REPORTS_DIR`: report output root
- `BENCHMARK_MODE`: benchmark profile (`demo` by default)
- `LLM_REVIEW_MODEL`: model override for live LLM path

## Benchmark

Generate deterministic demo artifacts:

```bash
python -m src.generate_demo_benchmark
```

Outputs:
- `reports/demo_benchmark/demo_results.json`
- `reports/demo_benchmark/demo_summary.csv`
- `reports/demo_benchmark/qualitative_case_gallery.md`

The benchmark dashboard tab shows:
- Total/pass/fail/warning counts
- Pass rate
- Category breakdown
- Qualitative case gallery
- Download buttons for JSON/CSV/Markdown artifacts

## Live Evaluation (Optional)

Live calls require both:
- `DEMO_MODE=false`
- `ALLOW_LIVE_RUNS=true`

And at least one API key source:
- `OPENAI_API_KEY` environment variable, or
- session-only key entered in the Streamlit sidebar.

The UI labels live actions as potentially consuming API credits.

## Security

- Do not commit `.env` files.
- Do not expose API keys in Space variables.
- Use Space **Secrets** for real credentials.
- Public demo mode disables live provider calls by default.
- Session-provided keys are in-memory only.

## Testing

```bash
python -m pytest tests -q
```

## Limitations

- Demo benchmark results are deterministic sample artifacts, not live benchmark claims.
- Full live evaluations require valid credentials and network access.
- HF free-tier persistent storage is not guaranteed.
- Docker runtime verification depends on local daemon availability.

## Portfolio Positioning

This repository demonstrates production-minded evaluation tooling:
- deployable Streamlit UX,
- safe public demo gating,
- deterministic benchmark artifact generation,
- reproducible CLI + CI workflow,
- explicit security controls for paid model access.
