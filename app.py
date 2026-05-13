from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from src.benchmark import (
    list_benchmark_reports,
    load_benchmark_report,
    write_demo_benchmark_artifacts,
)
from src.config import (
    ROOT,
    can_run_live_llm,
    list_yaml_configs,
    load_runtime_settings,
    load_yaml_config,
    resolve_repo_path,
)
from src.evaluation import evaluate_dataset, load_dataset
from src.llm_review import review_diff_with_llm
from src.rules import review_diff_text


EXAMPLE_FILES = {
    "Mixed config risks": ROOT / "examples" / "sample.diff",
    "SQL and subprocess": ROOT / "examples" / "sql_subprocess.diff",
    "Dangerous cleanup": ROOT / "examples" / "dangerous_file.diff",
    "Clean validation": ROOT / "examples" / "clean_validation.diff",
}


def read_example(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def render_issues(issues: list[dict]) -> None:
    if not issues:
        st.success("No issues detected by this review mode.")
        return

    for issue in issues:
        title = issue.get("title", "Issue")
        risk = issue.get("risk_level", "unknown")
        location = issue.get("file_path", "unknown")
        line_number = issue.get("line_number")
        if line_number:
            location = f"{location}:{line_number}"

        with st.container(border=True):
            left, right = st.columns([0.72, 0.28])
            left.subheader(title)
            right.metric("Risk", str(risk).upper())
            st.caption(f"{issue.get('category', 'other')} | {location}")
            st.write(issue.get("explanation", "No explanation provided."))
            st.code(issue.get("suggested_fix", "No suggested fix provided."), language="text")


def category_summary_frame() -> pd.DataFrame:
    counter: Counter[str] = Counter()
    for path in EXAMPLE_FILES.values():
        result = review_diff_text(read_example(path))
        counter.update(issue.category for issue in result.issues)
    if not counter:
        return pd.DataFrame({"category": [], "count": []})
    return pd.DataFrame(
        [{"category": category, "count": count} for category, count in sorted(counter.items())]
    )


def _relative_display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def _load_config_diff_path(config_path: str) -> Path | None:
    try:
        config = load_yaml_config(config_path)
    except Exception:
        return None
    raw = config.get("diff_file")
    if not raw:
        return None
    candidate = resolve_repo_path(raw)
    if candidate.exists():
        return candidate
    return None


def _ensure_demo_artifacts(settings_reports_dir: str) -> None:
    target = resolve_repo_path(f"{settings_reports_dir}/demo_benchmark/demo_results.json")
    if not target.exists():
        write_demo_benchmark_artifacts(f"{settings_reports_dir}/demo_benchmark")


def _render_runtime_sidebar() -> dict[str, object]:
    settings = load_runtime_settings()
    if settings.demo_mode:
        _ensure_demo_artifacts(settings.reports_dir)

    st.sidebar.header("Runtime Settings")
    st.sidebar.write(f"Current mode: **{settings.mode_label}**")
    st.sidebar.write(f"`DEMO_MODE`: `{settings.demo_mode}`")
    st.sidebar.write(f"`ALLOW_LIVE_RUNS`: `{settings.allow_live_runs}`")
    st.sidebar.write(f"`OPENAI_API_KEY` present: `{settings.openai_key_present}`")
    st.sidebar.write(f"`DEFAULT_CONFIG_PATH`: `{settings.default_config_path}`")
    st.sidebar.write(f"`REPORTS_DIR`: `{settings.reports_dir}`")
    selected_model = st.sidebar.text_input("LLM model", value=settings.llm_model)
    with st.sidebar.expander("Live test API key setup", expanded=not settings.demo_mode):
        st.write("Live model tests require:")
        st.code("DEMO_MODE=false\nALLOW_LIVE_RUNS=true\nOPENAI_API_KEY=<your key>", language="text")
        st.caption(
            "On Hugging Face, set OPENAI_API_KEY as a Secret. In local/private runs, "
            "you can also enter a session-only key below when live runs are enabled."
        )

    available_configs = list_yaml_configs()
    if settings.default_config_path not in available_configs:
        available_configs = [settings.default_config_path, *available_configs]
    selected_config = st.sidebar.selectbox(
        "Selected config file",
        available_configs,
        index=available_configs.index(settings.default_config_path) if settings.default_config_path in available_configs else 0,
    )

    report_paths = list_benchmark_reports(settings.reports_dir)
    default_report = f"{settings.reports_dir}/demo_benchmark/demo_results.json"
    if default_report not in report_paths:
        report_paths = [default_report, *report_paths]
    selected_report = st.sidebar.selectbox(
        "Selected benchmark report",
        report_paths,
        index=report_paths.index(default_report) if default_report in report_paths else 0,
    )

    session_key = st.session_state.get("session_api_key", "")
    if not settings.demo_mode and settings.allow_live_runs:
        session_key = st.sidebar.text_input(
            "Session API key (optional, not persisted)",
            type="password",
            value=session_key,
            help="Used only for this Streamlit session. Not written to disk.",
        )
        st.session_state["session_api_key"] = session_key

    st.sidebar.caption("Hugging Face free storage is ephemeral. Regenerate demo reports when needed.")
    return {
        "settings": settings,
        "selected_config": selected_config,
        "selected_report": selected_report,
        "session_key": session_key,
        "selected_model": selected_model,
    }


def _render_benchmark_tab(report_path: str, settings_mode: str) -> None:
    st.subheader("Benchmark & Qualitative Evaluation")
    st.info(
        f"Mode banner: `{settings_mode}`. Public hosted demo uses static sample benchmark artifacts unless explicitly switched to live mode with credentials."
    )

    try:
        report = load_benchmark_report(report_path)
    except Exception as exc:
        st.error(f"Unable to load benchmark report: {exc}")
        return

    summary = report.get("summary", {})
    metrics = st.columns(5)
    metrics[0].metric("Total cases", int(summary.get("total_cases", 0)))
    metrics[1].metric("Pass", int(summary.get("pass_count", 0)))
    metrics[2].metric("Fail", int(summary.get("fail_count", 0)))
    metrics[3].metric("Warning", int(summary.get("warning_count", 0)))
    metrics[4].metric("Pass rate", f"{summary.get('pass_rate', 0)}%")

    cases = report.get("cases", [])
    if not cases:
        st.warning("No cases found in benchmark report.")
        return

    df = pd.DataFrame(cases)
    st.markdown("### Summary Table")
    st.dataframe(df[["case_id", "category", "status", "qualitative_assessment"]], use_container_width=True)

    st.markdown("### Category Breakdown")
    category_breakdown = (
        df.groupby(["category", "status"]).size().reset_index(name="count").sort_values(["category", "status"])
    )
    st.dataframe(category_breakdown, use_container_width=True)

    st.markdown("### Failure/Error Examples")
    runtime_errors = df["runtime"].apply(lambda x: bool(x.get("error")) if isinstance(x, dict) else False)
    failures = df[(df["status"].isin(["fail", "warning"])) | runtime_errors]
    if failures.empty:
        st.success("No failure/error examples in this report.")
    else:
        st.dataframe(
            failures[["case_id", "category", "status", "notes", "qualitative_assessment"]],
            use_container_width=True,
        )

    st.markdown("### Qualitative Case Gallery")
    for case in cases:
        with st.container(border=True):
            st.write(f"**{case.get('case_id')}** | `{case.get('category')}` | status: `{case.get('status')}`")
            st.write(f"Expected: {case.get('expected_behavior')}")
            st.write(f"Observed: {case.get('observed_output')}")
            st.write(f"Assessment: {case.get('qualitative_assessment')}")
            st.write(f"Notes: {case.get('notes', '')}")
            st.code(case.get("input_prompt", ""), language="text")

    report_json = json.dumps(report, indent=2)
    st.download_button(
        "Download JSON report",
        data=report_json,
        file_name=Path(report_path).name,
        mime="application/json",
    )

    report_dir = resolve_repo_path(Path(report_path).parent)
    csv_path = report_dir / "demo_summary.csv"
    md_path = report_dir / "qualitative_case_gallery.md"
    if csv_path.exists():
        st.download_button(
            "Download CSV summary",
            data=csv_path.read_text(encoding="utf-8"),
            file_name=csv_path.name,
            mime="text/csv",
        )
    if md_path.exists():
        st.download_button(
            "Download Markdown qualitative report",
            data=md_path.read_text(encoding="utf-8"),
            file_name=md_path.name,
            mime="text/markdown",
        )


def main() -> None:
    st.set_page_config(page_title="LLM Red Team Evaluation Dashboard", layout="wide")
    st.title("LLM Red Team Evaluation Dashboard")

    runtime = _render_runtime_sidebar()
    settings = runtime["settings"]
    selected_config = runtime["selected_config"]
    selected_report = runtime["selected_report"]
    session_key = runtime["session_key"]
    selected_model = runtime["selected_model"]

    if settings.demo_mode:
        st.warning(
            "Public demo mode: live model calls are disabled. This demo uses sample benchmark reports. "
            "Clone the repo and set OPENAI_API_KEY to run full evaluations."
        )
    elif not settings.allow_live_runs:
        st.info("Live mode is selected, but ALLOW_LIVE_RUNS=false so live API calls remain disabled.")

    config_diff_path = _load_config_diff_path(selected_config)
    example_name = st.selectbox("Preloaded example diff", list(EXAMPLE_FILES))
    selected_diff = read_example(config_diff_path) if config_diff_path else read_example(EXAMPLE_FILES[example_name])

    uploaded = st.file_uploader("Upload a .diff or .patch file", type=["diff", "patch", "txt"])
    uploaded_text = None
    if uploaded:
        raw_uploaded = uploaded.getvalue()
        try:
            uploaded_text = raw_uploaded.decode("utf-8")
        except UnicodeDecodeError:
            uploaded_text = raw_uploaded.decode("utf-8", errors="replace")
            st.warning("Uploaded file is not valid UTF-8. Invalid bytes were replaced.")

    diff_text = st.text_area("Diff input", value=uploaded_text or selected_diff, height=320)

    env_key_present = settings.openai_key_present
    session_key_present = bool(session_key)
    key_available = env_key_present or session_key_present
    live_allowed = (not settings.demo_mode) and settings.allow_live_runs
    live_with_key_allowed = can_run_live_llm(settings, key_available)
    llm_checkbox_disabled = not live_with_key_allowed
    llm_help = "Consumes API credits when enabled."
    include_llm = st.checkbox(
        "Run live LLM-assisted review (may consume API credits)",
        value=False,
        disabled=llm_checkbox_disabled,
        help=llm_help,
    )

    if live_allowed and not key_available:
        st.info("No API key available. Set OPENAI_API_KEY or provide a session key in the sidebar.")
    if not live_allowed:
        st.caption("Live provider execution is currently disabled by runtime mode settings.")

    rule_result = review_diff_text(diff_text).to_dict()
    llm_result = None
    if include_llm and live_with_key_allowed:
        llm_result = review_diff_with_llm(diff_text, model=selected_model, api_key=session_key or None)

    summary_col, chart_col = st.columns([0.45, 0.55])
    with summary_col:
        st.subheader("Rule-based result")
        st.json(rule_result["summary"])
    with chart_col:
        st.subheader("Issue categories across examples")
        chart_data = category_summary_frame()
        if chart_data.empty:
            st.info("No categories detected across the example diffs.")
        else:
            st.bar_chart(chart_data.set_index("category"))

    tabs = st.tabs(
        [
            "Detected issues",
            "LLM-assisted result",
            "Structured JSON",
            "Evaluation",
            "Benchmark & Qualitative Evaluation",
        ]
    )

    with tabs[0]:
        render_issues(rule_result["issues"])

    with tabs[1]:
        if not include_llm:
            st.info("Enable live LLM-assisted review to run this optional path.")
        elif llm_result and llm_result.get("enabled") is False:
            st.warning(llm_result.get("error", "LLM-assisted review is unavailable."))
        else:
            render_issues(llm_result.get("issues", []) if llm_result else [])

    with tabs[2]:
        payload = {"rule_based": rule_result}
        if llm_result is not None:
            payload["llm_assisted"] = llm_result
        st.json(payload)
        st.download_button(
            "Download JSON",
            data=json.dumps(payload, indent=2),
            file_name="code_review_result.json",
            mime="application/json",
        )

    with tabs[3]:
        st.subheader("Evaluation on included artificial diffs")
        st.json(evaluate_dataset())
        with st.expander("Dataset labels"):
            st.dataframe(pd.DataFrame(load_dataset()), use_container_width=True)

    with tabs[4]:
        st.caption(f"Selected config: `{selected_config}` | Selected report: `{selected_report}`")
        _render_benchmark_tab(selected_report, settings.mode_label)

    st.caption(
        f"Resolved reports directory: `{_relative_display(settings.reports_dir_resolved)}`. "
        "On Hugging Face Spaces free tier, generated files are ephemeral."
    )


if __name__ == "__main__":
    main()
