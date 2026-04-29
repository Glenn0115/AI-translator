from translator.config import SCENE_PRESETS, TARGET_LANGUAGES, resolve_api_key
from translator.prompts import (
    build_analysis_prompt,
    build_review_prompt,
    build_translation_prompt,
)


def test_prompt_builders_pin_exact_schema_field_names():
    scene = next(iter(SCENE_PRESETS))
    analysis_prompt = build_analysis_prompt("Login", "", scene, "neutral", 6, 18)
    translation_prompt = build_translation_prompt("Login", "", scene, "neutral", {}, {}, 6, 18)
    review_prompt = build_review_prompt(
        "Login",
        "",
        scene,
        "neutral",
        {},
        {"en": "Sign in"},
        {},
        [],
        6,
        18,
    )

    for field_name in [
        "content_type",
        "intent",
        "target_tone",
        "length_reasoning",
        "placeholders",
        "constraints",
        "risks",
    ]:
        assert f'"{field_name}"' in analysis_prompt
    assert '"content_type": "button|hint|error|label|notification|other"' in analysis_prompt

    for prompt in [translation_prompt, review_prompt]:
        assert '"translations"' in prompt
        for language in TARGET_LANGUAGES:
            assert f'"{language.code}": "string"' in prompt

    for field_name in ["language_code", "issue", "action", "summary"]:
        assert f'"{field_name}"' in review_prompt

    for prompt in [analysis_prompt, translation_prompt, review_prompt]:
        assert "No extra keys" in prompt
        assert "No Chinese field names" in prompt


def test_deepseek_base_url_does_not_use_openai_api_key(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert resolve_api_key(explicit_base_url="https://api.deepseek.com") is None


def test_deepseek_base_url_uses_deepseek_api_key(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert resolve_api_key(explicit_base_url="https://api.deepseek.com") == "deepseek-key"


def test_explicit_api_key_wins_for_deepseek_base_url(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "deepseek-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert (
        resolve_api_key(
            explicit_api_key="explicit-key",
            explicit_base_url="https://api.deepseek.com",
        )
        == "explicit-key"
    )


def test_openai_api_key_still_used_for_non_deepseek(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert resolve_api_key() == "openai-key"
