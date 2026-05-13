"""Runtime configuration helpers for CLI and Streamlit modes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    normalized = raw.strip().lower()
    return normalized in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class RuntimeSettings:
    demo_mode: bool
    allow_live_runs: bool
    benchmark_mode: str
    default_config_path: str
    reports_dir: str
    llm_model: str
    openai_key_present: bool

    @property
    def mode_label(self) -> str:
        return "demo" if self.demo_mode else "live"

    @property
    def default_config_resolved(self) -> Path:
        return resolve_repo_path(self.default_config_path)

    @property
    def reports_dir_resolved(self) -> Path:
        return resolve_repo_path(self.reports_dir)


def load_runtime_settings() -> RuntimeSettings:
    return RuntimeSettings(
        demo_mode=_env_bool("DEMO_MODE", True),
        allow_live_runs=_env_bool("ALLOW_LIVE_RUNS", False),
        benchmark_mode=os.getenv("BENCHMARK_MODE", "demo"),
        default_config_path=os.getenv("DEFAULT_CONFIG_PATH", "evals/config.yaml"),
        reports_dir=os.getenv("REPORTS_DIR", "reports"),
        llm_model=os.getenv("LLM_REVIEW_MODEL", "gpt-4o-mini"),
        openai_key_present=bool(os.getenv("OPENAI_API_KEY")),
    )


def can_run_live_llm(settings: RuntimeSettings, key_present: bool) -> bool:
    return (not settings.demo_mode) and settings.allow_live_runs and key_present


def resolve_repo_path(raw_path: str | Path) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return ROOT / path


def load_yaml_config(path: str | Path) -> dict[str, Any]:
    resolved = resolve_repo_path(path)
    with resolved.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    if not isinstance(payload, dict):
        raise ValueError(f"Config at {resolved} must be a YAML mapping/object.")
    return payload


def list_yaml_configs(config_dir: str | Path = "evals") -> list[str]:
    resolved_dir = resolve_repo_path(config_dir)
    if not resolved_dir.exists():
        return []
    return sorted(str(path.relative_to(ROOT)).replace("\\", "/") for path in resolved_dir.glob("*.y*ml"))
