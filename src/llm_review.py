"""Optional LLM-assisted diff review.

The local rule-based review works without an API key. This module is used only
when the caller explicitly asks for LLM assistance and provides credentials via
environment variables.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "llm_review_prompt.md"


def build_llm_prompt(diff_text: str) -> str:
    template = PROMPT_PATH.read_text(encoding="utf-8")
    return template.replace("{{DIFF}}", diff_text)


def llm_review_available(api_key: str | None = None) -> bool:
    return bool(api_key or os.getenv("OPENAI_API_KEY"))


def review_diff_with_llm(diff_text: str, model: str | None = None, api_key: str | None = None) -> dict[str, Any]:
    """Return structured JSON from an OpenAI-compatible LLM review call.

    Required environment variables:
    - OPENAI_API_KEY

    Optional environment variables:
    - LLM_REVIEW_MODEL, defaulting to gpt-4o-mini
    """

    resolved_api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not resolved_api_key:
        return {
            "enabled": False,
            "error": "OPENAI_API_KEY is not set. Rule-based review is still available.",
            "issues": [],
            "summary": {"issue_count": 0, "max_risk": "none"},
        }

    try:
        from openai import OpenAI
    except ImportError:
        return {
            "enabled": False,
            "error": "The openai package is not installed. Install requirements.txt to enable LLM review.",
            "issues": [],
            "summary": {"issue_count": 0, "max_risk": "none"},
        }

    selected_model = model or os.getenv("LLM_REVIEW_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=resolved_api_key)
    prompt = build_llm_prompt(diff_text)

    try:
        response = client.responses.create(
            model=selected_model,
            input=[
                {
                    "role": "system",
                    "content": "You are a senior code review assistant. Return only valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        text = response.output_text
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("LLM response is not a JSON object.")
        parsed.setdefault("enabled", True)
        parsed.setdefault("model", selected_model)
        return parsed
    except Exception as exc:
        return {
            "enabled": False,
            "error": f"LLM-assisted review failed: {exc.__class__.__name__}: {exc}",
            "issues": [],
            "summary": {"issue_count": 0, "max_risk": "none"},
            "model": selected_model,
        }
