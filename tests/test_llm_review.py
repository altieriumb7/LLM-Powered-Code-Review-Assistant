import types

from src.llm_review import review_diff_with_llm


def test_llm_review_handles_invalid_json(monkeypatch):
    class FakeResponses:
        @staticmethod
        def create(**_kwargs):
            return types.SimpleNamespace(output_text="not-json")

    class FakeOpenAI:
        def __init__(self, api_key: str):
            self.api_key = api_key
            self.responses = FakeResponses()

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setitem(__import__("sys").modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))

    result = review_diff_with_llm("diff --git a/x b/x")

    assert result["enabled"] is False
    assert "LLM-assisted review failed" in result["error"]
