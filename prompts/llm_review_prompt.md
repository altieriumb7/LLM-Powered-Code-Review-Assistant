Review the following unified git diff as a senior code reviewer.

Focus on likely bugs, risky patterns, anti-patterns, security issues, and maintainability issues introduced by the added lines. Ignore unchanged code unless it is needed to explain the risk.

Return only valid JSON with this shape:

```json
{
  "summary": {
    "issue_count": 0,
    "max_risk": "none",
    "overall_explanation": "Short summary"
  },
  "issues": [
    {
      "category": "hardcoded_secret | unsafe_exception_handling | missing_input_validation | suspicious_todo | possible_sql_injection | dangerous_file_operation | insecure_subprocess_usage | other",
      "risk_level": "low | medium | high | critical",
      "file_path": "path/from/diff.py",
      "line_number": 123,
      "title": "Short issue title",
      "explanation": "Why this is risky in this patch.",
      "suggested_fix": "Concrete fix the author can apply."
    }
  ]
}
```

Diff:

```diff
{{DIFF}}
```
