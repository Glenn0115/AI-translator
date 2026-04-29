from translator.agent import LengthReport, LocalizationResult
from translator.schemas import TextAnalysis


def test_localization_result_serializes_evaluation():
    result = LocalizationResult(
        text="登录",
        context="登录页主按钮",
        scene="按钮",
        tone="友好、简洁",
        model="deepseek-chat",
        analysis=TextAnalysis(
            content_type="button",
            intent="进入账号体系",
            target_tone="友好、简洁",
            length_reasoning="按钮文案需要短",
            placeholders=[],
            constraints=[],
            risks=[],
        ),
        translations={"en": "Sign in"},
        issues=[],
        length_reports=[
            LengthReport(
                language_code="en",
                language_name="English",
                measure="words",
                used=2,
                limit=6,
                status="ok",
                text="Sign in",
            )
        ],
        glossary={"登录": {"en": "Sign in"}},
        evaluation={"metrics": [], "adaptation_notes": ["当前结果无明显风险。"]},
    )

    payload = result.to_dict()

    assert payload["evaluation"]["adaptation_notes"] == ["当前结果无明显风险。"]
    assert payload["input"]["model"] == "deepseek-chat"
