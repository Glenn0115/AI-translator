from __future__ import annotations

import json

from translator.config import SCENE_PRESETS, TARGET_LANGUAGES


ANALYSIS_OUTPUT_SCHEMA = """
Return exactly this JSON shape:
{
  "content_type": "button|hint|error|label|notification|other",
  "intent": "string",
  "target_tone": "string",
  "length_reasoning": "string",
  "placeholders": ["string"],
  "constraints": ["string"],
  "risks": ["string"]
}
No extra keys. No Chinese field names; use the English field names exactly as shown.
""".strip()


TRANSLATION_OUTPUT_SCHEMA = """
Return exactly this JSON shape:
{
  "translations": {
    "en": "string",
    "ja": "string",
    "ko": "string",
    "fr": "string",
    "es": "string",
    "de": "string",
    "it": "string",
    "pt": "string",
    "ru": "string",
    "ar": "string",
    "hi": "string",
    "id": "string",
    "th": "string"
  }
}
No extra keys. No Chinese field names; use the English field names exactly as shown.
""".strip()


REVIEW_OUTPUT_SCHEMA = """
Return exactly this JSON shape:
{
  "translations": {
    "en": "string",
    "ja": "string",
    "ko": "string",
    "fr": "string",
    "es": "string",
    "de": "string",
    "it": "string",
    "pt": "string",
    "ru": "string",
    "ar": "string",
    "hi": "string",
    "id": "string",
    "th": "string"
  },
  "issues": [
    {
      "language_code": "en",
      "issue": "string",
      "action": "string"
    }
  ],
  "summary": "string"
}
No extra keys. No Chinese field names; use the English field names exactly as shown.
""".strip()


def _format_languages() -> str:
    return "\n".join(
        f"- {language.code}: {language.label} / {language.native_name}"
        for language in TARGET_LANGUAGES
    )


def format_glossary(glossary: dict[str, dict[str, str]]) -> str:
    lines: list[str] = []
    for source_term, translations in glossary.items():
        pairs = ", ".join(f"{code}={text}" for code, text in sorted(translations.items()))
        lines.append(f"- {source_term}: {pairs}")
    return "\n".join(lines) if lines else "- 无"


def build_analysis_prompt(
    text: str,
    context: str,
    scene_label: str,
    tone: str,
    max_words: int,
    max_chars: int,
) -> str:
    scene_description = SCENE_PRESETS[scene_label].description
    return f"""
请先做语义理解，不要翻译。

源文案：{text}
上下文：{context or "无额外上下文"}
场景：{scene_label}
场景说明：{scene_description}
目标语气与风格：{tone}
目标约束：
- 空格分词语言尽量不超过 {max_words} 个词
- CJK/泰语尽量不超过 {max_chars} 个字符

请判断：
1. 这段文案在产品里的用途
2. 用户会在什么时刻看到它
3. 文案需要避免哪些翻译风险
4. 是否存在占位符、变量、品牌词、动作词
5. 长度控制应该如何理解

{ANALYSIS_OUTPUT_SCHEMA}

请只输出一个合法 json object，不要输出 markdown 或额外说明。
""".strip()


def build_translation_prompt(
    text: str,
    context: str,
    scene_label: str,
    tone: str,
    analysis_payload: dict,
    glossary: dict[str, dict[str, str]],
    max_words: int,
    max_chars: int,
) -> str:
    analysis_json = json.dumps(analysis_payload, ensure_ascii=False, indent=2)
    scene_description = SCENE_PRESETS[scene_label].description
    return f"""
你现在是产品本地化 Agent 的翻译执行器。请基于分析结果，输出 13 种语言的 UI 文案。

源文案：{text}
上下文：{context or "无额外上下文"}
场景：{scene_label}
场景说明：{scene_description}
目标语气与风格：{tone}

语义分析：
{analysis_json}

术语库（命中时优先使用）：
{format_glossary(glossary)}

硬性规则：
1. 输出必须覆盖以下语言代码，且只输出这些代码：
{_format_languages()}
2. 结果必须适配移动端 UI，避免解释腔和书面腔。
3. 空格分词语言尽量不超过 {max_words} 个词。
4. 日语、韩语、泰语尽量不超过 {max_chars} 个字符。
5. 保持语气统一，优先保证可用性。
6. 保留原文中的占位符、品牌词、数字、百分比和特殊符号。
7. 不要输出 markdown，不要补充说明。

{TRANSLATION_OUTPUT_SCHEMA}

请只输出一个合法 json object，不要输出 markdown 或额外说明。
""".strip()


def build_review_prompt(
    text: str,
    context: str,
    scene_label: str,
    tone: str,
    analysis_payload: dict,
    draft_translations: dict[str, str],
    glossary: dict[str, dict[str, str]],
    length_reports: list[dict[str, str | int]],
    max_words: int,
    max_chars: int,
) -> str:
    analysis_json = json.dumps(analysis_payload, ensure_ascii=False, indent=2)
    draft_json = json.dumps(draft_translations, ensure_ascii=False, indent=2)
    report_json = json.dumps(length_reports, ensure_ascii=False, indent=2)
    scene_description = SCENE_PRESETS[scene_label].description
    return f"""
你现在是产品本地化 Agent 的审核器。请检查并修正以下翻译。

源文案：{text}
上下文：{context or "无额外上下文"}
场景：{scene_label}
场景说明：{scene_description}
目标语气与风格：{tone}

语义分析：
{analysis_json}

当前翻译草稿：
{draft_json}

长度检测结果：
{report_json}

术语库：
{format_glossary(glossary)}

审核要求：
1. 如果某个语言明显超长，请压缩表达，但不要损失核心含义。
2. 如果风格不统一，请按照目标语气与风格保持一致。
3. 如果术语库命中，请优先校正为术语库版本。
4. 如果有潜在文化或动作词误译，请直接修正。
5. 保留全部 13 个语言代码。
6. 空格分词语言尽量不超过 {max_words} 个词。
7. 日语、韩语、泰语尽量不超过 {max_chars} 个字符。

{REVIEW_OUTPUT_SCHEMA}

请只输出一个合法 json object，不要输出 markdown 或额外说明；并在 issues 中列出你修过的问题。
""".strip()
