from translator.config import (
    SCENE_PRESETS,
    STYLE_PROFILES,
    derive_max_chars,
    resolve_tone_style,
    style_profile_options,
)
from translator.prompts import (
    build_analysis_prompt,
    build_review_prompt,
    build_translation_prompt,
)


def test_scene_presets_cover_core_ui_contexts():
    assert {"按钮", "提示", "错误", "标签", "通知"} <= set(SCENE_PRESETS)
    assert SCENE_PRESETS["按钮"].default_max_words == 6
    assert derive_max_chars("按钮", 12) == 36


def test_style_profiles_resolve_to_prompt_ready_text():
    assert "产品默认" in STYLE_PROFILES
    assert style_profile_options()[0] == "产品默认"

    resolved = resolve_tone_style("专业可信", "避免夸张表达")

    assert "专业" in resolved
    assert "避免夸张表达" in resolved


def test_style_profiles_fallback_and_ignore_blank_custom_tone():
    assert resolve_tone_style("不存在的风格") == STYLE_PROFILES["产品默认"]
    assert resolve_tone_style("专业可信", "   ") == STYLE_PROFILES["专业可信"]


def test_prompt_builders_include_scene_description_and_style_context():
    tone = resolve_tone_style("专业可信", "避免夸张表达")
    prompts = [
        build_analysis_prompt("登录", "", "按钮", tone, 6, 18),
        build_translation_prompt("登录", "", "按钮", tone, {}, {}, 6, 18),
        build_review_prompt("登录", "", "按钮", tone, {}, {"en": "Sign in"}, {}, [], 6, 18),
    ]

    for prompt in prompts:
        assert "场景说明：移动端按钮或 CTA，要求简洁、直接、可点击。" in prompt
        assert f"目标语气与风格：{tone}" in prompt


def test_review_prompt_applies_provided_style_instead_of_default_tone():
    tone = resolve_tone_style("正式明确")

    prompt = build_review_prompt("登录", "", "错误", tone, {}, {"en": "Sign in"}, {}, [], 14, 40)

    assert "请按照目标语气与风格保持一致" in prompt
    assert "统一成友好、简洁、产品化语气" not in prompt
