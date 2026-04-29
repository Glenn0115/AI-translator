from translator.agent import LengthReport
from translator.evaluator import build_evaluation_report
from translator.schemas import ReviewIssue


def test_evaluation_report_scores_and_glossary_hit_rate():
    report = build_evaluation_report(
        source_text="登录",
        translations={
            "en": "Sign in",
            "ja": "ログイン",
            "ko": "로그인",
            "fr": "Se connecter",
            "es": "Iniciar sesión",
            "de": "Anmelden",
            "it": "Accedi",
            "pt": "Entrar",
            "ru": "Войти",
            "ar": "تسجيل الدخول",
            "hi": "साइन इन",
            "id": "Masuk",
            "th": "เข้าสู่ระบบ",
        },
        issues=[],
        length_reports=[
            {"language_code": "en", "language_name": "English", "status": "ok", "used": 2, "limit": 6, "measure": "words", "text": "Sign in"},
            {"language_code": "de", "language_name": "Deutsch", "status": "tight", "used": 5, "limit": 6, "measure": "words", "text": "Anmelden"},
            {"language_code": "ar", "language_name": "العربية", "status": "ok", "used": 2, "limit": 6, "measure": "words", "text": "تسجيل الدخول"},
        ],
        glossary={"登录": {"en": "Sign in", "ja": "ログイン", "ko": "로그인"}},
    )

    metric_keys = {item["key"] for item in report["metrics"]}

    assert metric_keys == {"semantic_accuracy", "user_understanding", "consistency"}
    assert report["glossary_hit_rate"] == 1.0
    assert report["length_risk_languages"] == [{"code": "de", "status": "tight"}]
    assert report["rtl_languages"] == ["ar"]
    assert any("RTL" in item for item in report["adaptation_notes"])


def test_evaluation_penalizes_review_issues_and_over_limit_text():
    report = build_evaluation_report(
        source_text="保存失败",
        translations={"en": "Failed to save", "de": "Speichern fehlgeschlagen"},
        issues=[{"language_code": "en", "issue": "meaning drift", "action": "rewrote action verb"}],
        length_reports=[
            {"language_code": "en", "language_name": "English", "status": "ok", "used": 3, "limit": 6, "measure": "words", "text": "Failed to save"},
            {"language_code": "de", "language_name": "Deutsch", "status": "over_limit", "used": 8, "limit": 6, "measure": "words", "text": "Speichern fehlgeschlagen"},
        ],
        glossary={},
    )

    scores = {item["key"]: item["score"] for item in report["metrics"]}

    assert scores["semantic_accuracy"] < 1.0
    assert scores["user_understanding"] < 1.0
    assert {"code": "de", "status": "over_limit"} in report["length_risk_languages"]


def test_evaluation_handles_empty_inputs_without_crashing():
    report = build_evaluation_report(
        source_text="",
        translations={},
        issues=[],
        length_reports=[],
        glossary={},
    )

    scores = {item["key"]: item["score"] for item in report["metrics"]}

    assert scores == {
        "semantic_accuracy": 1.0,
        "user_understanding": 1.0,
        "consistency": 1.0,
    }
    assert report["glossary_hit_rate"] == 1.0
    assert report["length_risk_languages"] == []
    assert report["rtl_languages"] == []
    assert report["adaptation_notes"] == ["当前结果无明显长度、RTL 或术语一致性风险。"]


def test_evaluation_handles_unknown_and_malformed_length_reports():
    report = build_evaluation_report(
        source_text="Profile",
        translations={"en": "Profile"},
        issues=[],
        length_reports=[
            {"language_code": "en", "status": "unknown"},
            {"language_code": "fr", "status": []},
            {"status": "tight"},
            {"language_code": "de", "status": "over_limit"},
        ],
        glossary={},
    )

    assert report["length_risk_languages"] == [
        {"code": "unknown", "status": "tight"},
        {"code": "de", "status": "over_limit"},
    ]
    assert any("unknown" in item for item in report["adaptation_notes"])
    assert any("de" in item for item in report["adaptation_notes"])


def test_evaluation_normalizes_length_report_dataclass():
    report = build_evaluation_report(
        source_text="Continue",
        translations={"de": "Weiter"},
        issues=[],
        length_reports=[
            LengthReport(
                language_code="de",
                language_name="Deutsch",
                measure="words",
                used=7,
                limit=6,
                status="over_limit",
                text="Weiter",
            )
        ],
        glossary={},
    )

    assert report["length_risk_languages"] == [{"code": "de", "status": "over_limit"}]


def test_evaluation_normalizes_pydantic_review_issue():
    report = build_evaluation_report(
        source_text="保存",
        translations={"en": "Save"},
        issues=[
            ReviewIssue(
                language_code="en",
                issue="semantic drift",
                action="rewrote to preserve intent",
            )
        ],
        length_reports=[],
        glossary={},
    )

    scores = {item["key"]: item["score"] for item in report["metrics"]}
    assert scores["semantic_accuracy"] == 0.87


def test_glossary_miss_and_absent_languages_affect_hit_rate_only_for_returned_translations():
    report = build_evaluation_report(
        source_text="登录",
        translations={"en": "Log in"},
        issues=[],
        length_reports=[],
        glossary={"登录": {"en": "Sign in", "ja": "ログイン"}},
    )

    scores = {item["key"]: item["score"] for item in report["metrics"]}

    assert report["glossary_hit_rate"] == 0.0
    assert scores["consistency"] == 0.0
    assert any("术语库" in item for item in report["adaptation_notes"])


def test_evaluation_coerces_non_string_values_without_crashing():
    report = build_evaluation_report(
        source_text=123,
        translations={"en": 456, "ja": None},
        issues=[],
        length_reports=[{"language_code": None, "status": "tight"}],
        glossary={123: {"en": 456, "ja": None}},
    )

    assert report["glossary_hit_rate"] == 1.0
    assert report["length_risk_languages"] == [{"code": "unknown", "status": "tight"}]


def test_many_issues_clamp_semantic_accuracy_at_zero():
    report = build_evaluation_report(
        source_text="Pay now",
        translations={"en": "Pay now"},
        issues=[
            {"language_code": "en", "issue": "meaning drift", "action": "semantic mismatch"}
            for _ in range(20)
        ],
        length_reports=[],
        glossary={},
    )

    scores = {item["key"]: item["score"] for item in report["metrics"]}

    assert scores["semantic_accuracy"] == 0.0


def test_rtl_languages_follow_translation_insertion_order():
    report = build_evaluation_report(
        source_text="Open",
        translations={"en": "Open", "ar": "فتح", "fr": "Ouvrir"},
        issues=[],
        length_reports=[],
        glossary={},
    )

    assert report["rtl_languages"] == ["ar"]
