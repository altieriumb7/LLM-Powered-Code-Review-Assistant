from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from src.evaluation import evaluate_dataset, load_dataset
from src.llm_review import llm_review_available, review_diff_with_llm
from src.rules import review_diff_text


ROOT = Path(__file__).resolve().parent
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


def main() -> None:
    st.set_page_config(page_title="LLM-Powered Code Review Assistant", layout="wide")
    st.title("LLM-Powered Code Review Assistant")

    example_name = st.selectbox("Preloaded example diff", list(EXAMPLE_FILES))
    selected_diff = read_example(EXAMPLE_FILES[example_name])

    uploaded = st.file_uploader("Upload a .diff or .patch file", type=["diff", "patch", "txt"])
    uploaded_text = uploaded.getvalue().decode("utf-8") if uploaded else None

    diff_text = st.text_area(
        "Diff input",
        value=uploaded_text or selected_diff,
        height=320,
    )

    include_llm = st.checkbox(
        "Run optional LLM-assisted review",
        value=False,
        help="Requires OPENAI_API_KEY in the environment.",
    )

    rule_result = review_diff_text(diff_text).to_dict()
    llm_result = None
    if include_llm:
        llm_result = review_diff_with_llm(diff_text)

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

    tabs = st.tabs(["Detected issues", "LLM-assisted result", "Structured JSON", "Evaluation"])
    with tabs[0]:
        render_issues(rule_result["issues"])

    with tabs[1]:
        if not include_llm:
            st.info("Enable LLM-assisted review to run this optional path.")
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

    if include_llm and not llm_review_available():
        st.caption("LLM-assisted review needs OPENAI_API_KEY. Rule-based review runs locally.")


if __name__ == "__main__":
    main()
