from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Mapping


RTL_LANGUAGE_CODES = {"ar"}
UNKNOWN_LANGUAGE_CODE = "unknown"


def _as_mapping(item: Any) -> dict[str, Any]:
    if is_dataclass(item):
        return asdict(item)
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if isinstance(item, Mapping):
        return dict(item)
    raise TypeError(f"Unsupported evaluation item: {type(item)!r}")


def _clamp(value: float) -> float:
    return round(max(0.0, min(1.0, value)), 2)


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _language_code(value: Any) -> str:
    code = _clean_text(value)
    return code if code else UNKNOWN_LANGUAGE_CODE


def _semantic_accuracy(issues: list[dict[str, Any]]) -> float:
    penalty = 0.08 * len(issues)
    high_risk_markers = ("meaning", "semantic", "误译", "语义", "偏离", "遗漏")
    for issue in issues:
        issue_text = f"{issue.get('issue', '')} {issue.get('action', '')}".lower()
        if any(marker in issue_text for marker in high_risk_markers):
            penalty += 0.05
    return _clamp(1.0 - penalty)


def _user_understanding(length_reports: list[dict[str, Any]]) -> float:
    if not length_reports:
        return 1.0

    weights = {"ok": 1.0, "tight": 0.86, "over_limit": 0.62}
    total = sum(weights.get(str(item.get("status")), 0.75) for item in length_reports)
    return _clamp(total / len(length_reports))


def _glossary_hit_rate(
    source_text: Any,
    translations: Mapping[str, Any],
    glossary: Mapping[Any, Mapping[str, Any]],
) -> float:
    normalized_source = _clean_text(source_text)
    expected = next(
        (targets for term, targets in glossary.items() if _clean_text(term) == normalized_source),
        None,
    )
    if not expected:
        return 1.0

    checked = 0
    hits = 0
    for language_code, target_text in expected.items():
        # Absent languages are ignored because evaluation only scores returned translations.
        if language_code not in translations:
            continue
        checked += 1
        if _clean_text(translations[language_code]) == _clean_text(target_text):
            hits += 1

    if checked == 0:
        return 1.0
    return _clamp(hits / checked)


def _consistency(
    source_text: Any,
    translations: Mapping[str, Any],
    glossary: Mapping[Any, Mapping[str, Any]],
    issues: list[dict[str, Any]],
) -> float:
    glossary_score = _glossary_hit_rate(source_text, translations, glossary)
    consistency_issue_count = sum(
        1
        for item in issues
        if "术语" in str(item.get("issue", "")) or "glossary" in str(item.get("issue", "")).lower()
    )
    return _clamp(glossary_score - consistency_issue_count * 0.08)


def _length_risks(length_reports: list[dict[str, Any]]) -> list[dict[str, str]]:
    risks: list[dict[str, str]] = []
    for item in length_reports:
        status = _clean_text(item.get("status"))
        if status in {"tight", "over_limit"}:
            risks.append({"code": _language_code(item.get("language_code")), "status": status})
    return risks


def _rtl_languages(translations: Mapping[str, Any]) -> list[str]:
    return [code for code in translations if code in RTL_LANGUAGE_CODES]


def _adaptation_notes(
    length_reports: list[dict[str, Any]],
    translations: Mapping[str, Any],
    glossary_hit_rate: float,
) -> list[str]:
    notes: list[str] = []
    over_limit = [item for item in length_reports if item.get("status") == "over_limit"]
    tight = [item for item in length_reports if item.get("status") == "tight"]

    if over_limit:
        codes = ", ".join(_language_code(item.get("language_code")) for item in over_limit)
        notes.append(f"长度适配：{codes} 超出限制，建议提供短文案备选或检查 UI 容器宽度。")
    if tight:
        codes = ", ".join(_language_code(item.get("language_code")) for item in tight)
        notes.append(f"长度适配：{codes} 接近上限，发布前建议在真实界面预览。")
    if _rtl_languages(translations):
        notes.append("布局适配：阿拉伯语为 RTL，需要检查文本方向、图标顺序和左右边距。")
    if glossary_hit_rate < 1.0:
        notes.append("一致性适配：术语库未完全命中，建议人工复核品牌词和高频功能名。")
    if not notes:
        notes.append("当前结果无明显长度、RTL 或术语一致性风险。")

    return notes


def build_evaluation_report(
    source_text: Any,
    translations: Mapping[str, Any],
    issues: list[Any],
    length_reports: list[Any],
    glossary: Mapping[Any, Mapping[str, Any]],
) -> dict[str, Any]:
    normalized_issues = [_as_mapping(item) for item in issues]
    normalized_reports = [_as_mapping(item) for item in length_reports]
    glossary_hit_rate = _glossary_hit_rate(source_text, translations, glossary)

    return {
        "metrics": [
            {
                "key": "semantic_accuracy",
                "label": "语义准确率",
                "score": _semantic_accuracy(normalized_issues),
                "rationale": "基于审校问题数量和语义类风险进行扣分，用于提示人工复核优先级。",
            },
            {
                "key": "user_understanding",
                "label": "用户理解度",
                "score": _user_understanding(normalized_reports),
                "rationale": "基于长度状态估算用户在真实 UI 中快速理解文案的概率。",
            },
            {
                "key": "consistency",
                "label": "一致性指标",
                "score": _consistency(source_text, translations, glossary, normalized_issues),
                "rationale": "基于术语库命中情况和审校问题中的术语一致性风险计算。",
            },
        ],
        "glossary_hit_rate": glossary_hit_rate,
        "length_risk_languages": _length_risks(normalized_reports),
        "rtl_languages": _rtl_languages(translations),
        "adaptation_notes": _adaptation_notes(normalized_reports, translations, glossary_hit_rate),
    }
