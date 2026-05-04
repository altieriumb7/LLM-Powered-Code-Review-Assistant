# LLM-Powered Code Review Assistant

Portfolio-quality code review assistant that analyzes unified git diffs and flags likely bugs, risky patterns, anti-patterns, and maintainability issues.

The project runs locally in rule-based mode without any API key. LLM-assisted review is optional and is enabled only when `OPENAI_API_KEY` is available in the environment.

## Features

- Unified diff and PR-style patch parsing
- Rule-based static analysis for added lines
- Optional LLM-assisted review with structured JSON output
- Artificial example PR diffs for testing and demo use
- Evaluation logic for true positives, false positives, precision, recall, and F1-score
- CLI entry point
- Streamlit demo with upload, paste, examples, issue cards, JSON preview, and summary chart

## Detectors

The local rule engine detects:

- Hardcoded secret-like assignments
- Unsafe broad exception handling
- Missing nearby input validation
- Suspicious TODO, FIXME, HACK, and XXX comments
- Possible SQL injection patterns
- Dangerous file operations
- Insecure subprocess or shell command usage

## Project Structure

```text
data/
examples/
prompts/
reports/
src/
tests/
app.py
README.md
requirements.txt
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS or Linux, use:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

## CLI Usage

Review a diff with local rules:

```bash
python -m src.review_diff --file examples/sample.diff --pretty
```

Required command from the project brief:

```bash
python -m src.review_diff --file examples/sample.diff
```

Run evaluation on the included artificial dataset:

```bash
python -m src.review_diff --evaluate --pretty
```

Run optional LLM-assisted review:

```bash
set OPENAI_API_KEY=your_api_key_here
python -m src.review_diff --file examples/sample.diff --llm --pretty
```

On macOS or Linux:

```bash
export OPENAI_API_KEY=your_api_key_here
python -m src.review_diff --file examples/sample.diff --llm --pretty
```

## Streamlit Demo

```bash
streamlit run app.py
```

The demo supports pasted diffs, uploaded patch files, and preloaded example diffs. It shows rule-based findings, optional LLM findings, structured JSON, a category summary chart, and evaluation on the included artificial dataset.

## Evaluation

The included dataset lives in `data/evaluation_dataset.json` and points to artificial diffs in `examples/`.

Metrics are computed from the included labels at runtime. This project does not claim fixed benchmark performance, and the README intentionally does not report invented evaluation numbers. Run this command to compute the current metrics:

```bash
python -m src.review_diff --evaluate --pretty
```

## Testing

```bash
pytest
```

The tests cover diff parsing, rule-based detection, JSON serialization shape, and evaluation metrics.

## Optional LLM Mode

LLM-assisted review is implemented as an optional second pass. It reads the full diff, classifies risk, explains issues, suggests concrete fixes, and asks the model to return structured JSON.

Required environment variable:

- `OPENAI_API_KEY`

Optional environment variable:

- `LLM_REVIEW_MODEL`, default: `gpt-4o-mini`

If no API key is set, the application returns a clear unavailable message and continues to work in local rule-based mode.

## Fine-Tuning Placeholder

This project does not claim CodeLlama fine-tuning or any other model fine-tuning. A real fine-tuning extension would require:

- A larger labeled dataset of diffs and human review comments
- A train, validation, and test split with leakage checks
- A model-specific training pipeline
- Safety evaluation for hallucinated findings and missed high-severity issues
- Cost, latency, and deployment analysis

The current implementation is a practical local rule engine plus optional LLM prompting.

## Limitations

- Rule-based detection is intentionally conservative and pattern-based.
- Findings are generated from diffs, not full repository context.
- Missing input validation detection uses nearby-line heuristics and can produce false positives.
- LLM output should be treated as review assistance, not as an authority.
- Secret examples in this repository are artificial and non-functional.

## Ethical Notes

This tool is designed to assist reviewers, not replace them. Automated review can miss subtle defects and can overstate risk. Use it to prioritize human attention, keep humans accountable for merge decisions, and avoid sending proprietary code to an external LLM provider unless your organization permits it.
