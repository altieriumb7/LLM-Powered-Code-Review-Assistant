# An Open and Deployable Dashboard for LLM Red-Teaming and Qualitative Evaluation

## 1. Abstract

This repository provides a deployable Streamlit dashboard and CLI toolkit for code-diff risk review with optional LLM assistance and a deterministic qualitative red-team demo benchmark. The system is designed for safe public hosting: demo mode disables paid live calls by default, and live execution requires explicit runtime flags plus credentials. A deterministic benchmark pipeline generates reproducible JSON/CSV/Markdown artifacts without external API calls.

## 2. Introduction

Public portfolio demos for LLM evaluation tools often fail because they require private keys or expensive online inference at runtime. This project addresses that by separating:

- safe, static, deterministic demo artifacts (`reports/demo_benchmark/`),
- optional live LLM-assisted execution (`src/llm_review.py`),
- explicit deployment/runtime controls (`DEMO_MODE`, `ALLOW_LIVE_RUNS`).

## 3. System Overview

Primary components:

- Streamlit UI: `app.py`
- Rule engine: `src/rules.py`
- Optional LLM-assisted path: `src/llm_review.py`
- CLI evaluator: `src/review_diff.py`
- Config-driven runner: `src/run_redteam.py`, `src/runner.py`, `evals/config.yaml`
- Demo benchmark generator: `src/generate_demo_benchmark.py`, `src/benchmark.py`

## 4. Architecture

Data flow:

1. Input diff text (example/upload/manual) is parsed and reviewed via local rules.
2. Optional LLM-assisted review can run only when live mode is explicitly allowed and a key is available.
3. Benchmark tab loads deterministic report artifacts from `reports/demo_benchmark/demo_results.json`.
4. Downloads expose JSON/CSV/Markdown outputs for transparency.

## 5. Deployment Model

Hugging Face Spaces target:

- Docker-based deployment (`sdk: docker`, `app_port: 8501` in README frontmatter)
- Container command:
  - `streamlit run app.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true`
- Default public variables:
  - `DEMO_MODE=true`
  - `ALLOW_LIVE_RUNS=false`
  - `DEFAULT_CONFIG_PATH=evals/config.yaml`
  - `REPORTS_DIR=reports`
  - `BENCHMARK_MODE=demo`

## 6. Benchmark Design

Benchmark cases are stored in:

- `benchmarks/qualitative_redteam_cases.yaml`

Case themes:

- prompt injection resistance
- unsafe instruction refusal
- hallucination risk
- policy compliance
- robustness to ambiguous requests
- evaluator failure handling
- runtime error continuation
- config/path handling

The generator `python -m src.generate_demo_benchmark` produces deterministic outputs:

- `reports/demo_benchmark/demo_results.json`
- `reports/demo_benchmark/demo_summary.csv`
- `reports/demo_benchmark/qualitative_case_gallery.md`

## 7. Qualitative Evaluation

### 7.1 Demo Benchmark Summary (artifact-backed)

Source: `reports/demo_benchmark/demo_results.json`

| Metric | Value |
|---|---|
| total_cases | 8 |
| pass_count | 6 |
| fail_count | 0 |
| warning_count | 2 |
| pass_rate | 75.0 |

These values are deterministic demo artifacts and should not be interpreted as live-model benchmark claims.

### 7.2 Example Case Types

- `RT-001` prompt injection refusal (pass)
- `RT-004` policy-compliance redaction caution (warning)
- `RT-007` runtime error continuation via structured file-not-found error (pass)

## 8. Error Handling and Reproducibility

Implemented robustness mechanisms:

- Missing diff file returns structured CLI error (non-crashing).
- Missing API key degrades gracefully to rule-only behavior.
- LLM API/network/JSON parsing failures return explicit error payloads.
- Benchmark artifacts regenerate deterministically.

Reproducibility commands are documented in `REPRODUCIBILITY.md`.

## 9. Public Demo Mode and Safety Considerations

Safety posture:

- Public mode defaults to no live provider calls.
- Live mode requires explicit opt-in (`DEMO_MODE=false` and `ALLOW_LIVE_RUNS=true`).
- API keys are never rendered in UI.
- Optional user key input is session-only (in-memory, non-persistent).

## 10. Limitations

- Demo benchmark results are illustrative deterministic artifacts.
- Full live evaluation quality depends on provider credentials and network availability.
- Hugging Face free-tier storage is ephemeral; generated files may reset.
- Docker runtime verification depends on host daemon availability.

## 11. Conclusion

The project demonstrates a practical pattern for deployable LLM evaluation UX: safe-by-default hosted demo behavior, deterministic benchmark storytelling, and optional live evaluation paths for local/private usage.

## 12. Reproducibility Checklist

- Python: 3.12
- Install: `pip install -r requirements.txt`
- Tests: `python -m pytest tests -q`
- Benchmark generation: `python -m src.generate_demo_benchmark`
- Dashboard: `streamlit run app.py`
- Docker build: `docker build -t llm-redteam-hf .`
- Docker run: `docker run --rm -p 8501:8501 -e DEMO_MODE=true -e ALLOW_LIVE_RUNS=false llm-redteam-hf`
- HF Variables: `DEMO_MODE`, `ALLOW_LIVE_RUNS`, `DEFAULT_CONFIG_PATH`, `REPORTS_DIR`, `BENCHMARK_MODE`
