from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Mapping

from openai import OpenAI
from pydantic import BaseModel

from translator.config import (
    DEFAULT_TONE,
    LANGUAGE_INDEX,
    SCENE_PRESETS,
    TARGET_LANGUAGES,
    derive_max_chars,
    merge_glossaries,
    resolve_api_key,
    resolve_base_url,
    resolve_model_name,
)
from translator.evaluator import build_evaluation_report
from translator.prompts import (
    build_analysis_prompt,
    build_review_prompt,
    build_translation_prompt,
)
from translator.schemas import ReviewIssue, ReviewResult, TextAnalysis, TranslationDraft


class MissingAPIKeyError(RuntimeError):
    pass


@dataclass
class LengthReport:
    language_code: str
    language_name: str
    measure: str
    used: int
    limit: int
    status: str
    text: str


@dataclass
class LocalizationResult:
    text: str
    context: str
    scene: str
    tone: str
    model: str
    analysis: TextAnalysis
    translations: dict[str, str]
    issues: list[ReviewIssue]
    length_reports: list[LengthReport]
    glossary: dict[str, dict[str, str]]
    evaluation: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "input": {
                "text": self.text,
                "context": self.context,
                "scene": self.scene,
                "tone": self.tone,
                "model": self.model,
            },
            "analysis": self.analysis.model_dump(),
            "translations": self.translations,
            "issues": [issue.model_dump() for issue in self.issues],
            "length_reports": [asdict(report) for report in self.length_reports],
            "glossary": self.glossary,
            "evaluation": self.evaluation,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class LocalizationAgent:
    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        resolved_base_url = resolve_base_url(base_url)
        resolved_api_key = resolve_api_key(api_key, explicit_base_url=resolved_base_url)
        self.model = resolve_model_name(model)
        self.base_url = resolved_base_url
        self.client = (
            OpenAI(api_key=resolved_api_key, base_url=resolved_base_url)
            if resolved_api_key
            else None
        )

    def localize(
        self,
        text: str,
        context: str = "",
        scene: str = "按钮",
        tone: str = DEFAULT_TONE,
        max_words: int | None = None,
        custom_glossary: dict[str, dict[str, str]] | None = None,
    ) -> LocalizationResult:
        self._ensure_client()

        cleaned_text = text.strip()
        if not cleaned_text:
            raise ValueError("请输入中文文案。")
        if scene not in SCENE_PRESETS:
            raise ValueError(f"不支持的场景：{scene}")

        scene_preset = SCENE_PRESETS[scene]
        resolved_max_words = max_words or scene_preset.default_max_words
        resolved_max_chars = derive_max_chars(scene, resolved_max_words)
        glossary = merge_glossaries(custom_glossary)

        analysis = self._parse_step(
            schema=TextAnalysis,
            prompt=build_analysis_prompt(
                text=cleaned_text,
                context=context.strip(),
                scene_label=scene,
                tone=tone,
                max_words=resolved_max_words,
                max_chars=resolved_max_chars,
            ),
            temperature=0.1,
        )

        draft = self._parse_step(
            schema=TranslationDraft,
            prompt=build_translation_prompt(
                text=cleaned_text,
                context=context.strip(),
                scene_label=scene,
                tone=tone,
                analysis_payload=analysis.model_dump(),
                glossary=glossary,
                max_words=resolved_max_words,
                max_chars=resolved_max_chars,
            ),
            temperature=0.25,
        )
        draft_translations = self._normalize_translations(draft.translations)
        draft_translations = self._apply_exact_glossary(cleaned_text, draft_translations, glossary)
        draft_length_reports = self._build_length_reports(
            translations=draft_translations,
            max_words=resolved_max_words,
            max_chars=resolved_max_chars,
        )

        review = self._parse_step(
            schema=ReviewResult,
            prompt=build_review_prompt(
                text=cleaned_text,
                context=context.strip(),
                scene_label=scene,
                tone=tone,
                analysis_payload=analysis.model_dump(),
                draft_translations=draft_translations,
                glossary=glossary,
                length_reports=[asdict(item) for item in draft_length_reports],
                max_words=resolved_max_words,
                max_chars=resolved_max_chars,
            ),
            temperature=0.1,
        )
        final_translations = self._normalize_translations(review.translations)
        final_translations = self._apply_exact_glossary(cleaned_text, final_translations, glossary)
        final_length_reports = self._build_length_reports(
            translations=final_translations,
            max_words=resolved_max_words,
            max_chars=resolved_max_chars,
        )
        evaluation = build_evaluation_report(
            source_text=cleaned_text,
            translations=final_translations,
            issues=review.issues,
            length_reports=final_length_reports,
            glossary=glossary,
        )

        return LocalizationResult(
            text=cleaned_text,
            context=context.strip(),
            scene=scene,
            tone=tone,
            model=self.model,
            analysis=analysis,
            translations=final_translations,
            issues=review.issues,
            length_reports=final_length_reports,
            glossary=glossary,
            evaluation=evaluation,
        )

    def localize_batch(
        self,
        payload: Mapping[str, str],
        context: str = "",
        scene: str = "按钮",
        tone: str = DEFAULT_TONE,
        max_words: int | None = None,
        custom_glossary: dict[str, dict[str, str]] | None = None,
    ) -> dict[str, dict[str, str]]:
        results: dict[str, dict[str, str]] = {}
        for key, value in payload.items():
            result = self.localize(
                text=value,
                context=context,
                scene=scene,
                tone=tone,
                max_words=max_words,
                custom_glossary=custom_glossary,
            )
            results[key] = result.translations
        return results

    def _ensure_client(self) -> None:
        if not self.client:
            raise MissingAPIKeyError(
                "未检测到可用 API Key。请先在环境变量或 .env 中配置 "
                "OPENAI_API_KEY 或 DEEPSEEK_API_KEY。"
            )

    def _parse_step(self, schema: type[BaseModel], prompt: str, temperature: float) -> Any:
        request_kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是一个面向移动端 UI 的本地化 Agent。"
                        "请严格遵守长度、语气、术语和结构化输出约束。"
                        "You must return a valid json object."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 1800,
        }
        if "reasoner" not in self.model:
            request_kwargs["temperature"] = temperature

        response = self.client.chat.completions.create(**request_kwargs)
        content = response.choices[0].message.content if response.choices else None
        if not content:
            raise RuntimeError("模型没有返回可解析内容，请重试。")

        payload = self._loads_json(content)
        return schema.model_validate(payload)

    def _loads_json(self, raw_content: str) -> dict[str, Any]:
        cleaned = raw_content.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```JSON")
            cleaned = cleaned.removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"模型返回的内容不是合法 JSON：{exc.msg}") from exc

    def _normalize_translations(self, translations: Mapping[str, str]) -> dict[str, str]:
        normalized: dict[str, str] = {}
        missing_codes: list[str] = []

        for language in TARGET_LANGUAGES:
            value = translations.get(language.code, "")
            cleaned_value = value.strip() if isinstance(value, str) else ""
            if not cleaned_value:
                missing_codes.append(language.code)
                continue
            normalized[language.code] = cleaned_value

        if missing_codes:
            missing_label = ", ".join(missing_codes)
            raise ValueError(f"模型输出缺少语言：{missing_label}")

        return normalized

    def _apply_exact_glossary(
        self,
        source_text: str,
        translations: dict[str, str],
        glossary: dict[str, dict[str, str]],
    ) -> dict[str, str]:
        exact_match = glossary.get(source_text.strip())
        if not exact_match:
            return translations

        patched = translations.copy()
        for code, term in exact_match.items():
            if code in patched:
                patched[code] = term
        return patched

    def _build_length_reports(
        self,
        translations: Mapping[str, str],
        max_words: int,
        max_chars: int,
    ) -> list[LengthReport]:
        reports: list[LengthReport] = []
        for code, text in translations.items():
            language = LANGUAGE_INDEX[code]
            if language.length_mode == "chars":
                used = len(re.sub(r"\s+", "", text))
                limit = max_chars
                measure = "chars"
            else:
                used = len(re.findall(r"\S+", text))
                limit = max_words
                measure = "words"

            if used > limit:
                status = "over_limit"
            elif used >= max(1, int(limit * 0.85)):
                status = "tight"
            else:
                status = "ok"

            reports.append(
                LengthReport(
                    language_code=code,
                    language_name=language.native_name,
                    measure=measure,
                    used=used,
                    limit=limit,
                    status=status,
                    text=text,
                )
            )

        return reports
