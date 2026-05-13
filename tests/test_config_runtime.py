from src.config import can_run_live_llm, load_runtime_settings


def test_demo_mode_disables_live_execution(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("ALLOW_LIVE_RUNS", "true")
    settings = load_runtime_settings()
    assert can_run_live_llm(settings, key_present=True) is False


def test_missing_openai_key_does_not_crash_config(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("ALLOW_LIVE_RUNS", "true")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = load_runtime_settings()
    assert settings.openai_key_present is False
    assert can_run_live_llm(settings, key_present=False) is False
