# Reproducibility Checklist

## Environment

- Python: `3.12`
- Main app: `app.py`
- CLI: `python -m src.review_diff` and `python -m src.run_redteam --config evals/config.yaml`

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Test

```bash
python -m pytest tests -q
```

## Run Streamlit

```bash
streamlit run app.py
```

## Docker

```bash
docker build -t llm-redteam-hf .
docker run --rm -p 8501:8501 -e DEMO_MODE=true -e ALLOW_LIVE_RUNS=false llm-redteam-hf
```

## Hugging Face Spaces Settings

- SDK: `Docker`
- Port: `8501`
- Variables:
  - `DEMO_MODE=true`
  - `ALLOW_LIVE_RUNS=false`
  - `DEFAULT_CONFIG_PATH=evals/config.yaml`
  - `REPORTS_DIR=reports`
  - `BENCHMARK_MODE=demo`
- Optional Secret:
  - `OPENAI_API_KEY`

## Benchmark Generation

```bash
python -m src.generate_demo_benchmark
```

Expected outputs:
- `reports/demo_benchmark/demo_results.json`
- `reports/demo_benchmark/demo_summary.csv`
- `reports/demo_benchmark/qualitative_case_gallery.md`

## Environment Variables

- `DEMO_MODE`
- `ALLOW_LIVE_RUNS`
- `OPENAI_API_KEY`
- `DEFAULT_CONFIG_PATH`
- `REPORTS_DIR`
- `BENCHMARK_MODE`
- `LLM_REVIEW_MODEL`

## Known Limitations

- Demo benchmark artifacts are deterministic samples, not live provider benchmark claims.
- Live LLM runs require valid credentials and network access.
- Hugging Face free-tier filesystem is ephemeral.
- Docker verification depends on local daemon availability.
