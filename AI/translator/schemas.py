from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TextAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_type: Literal["button", "hint", "error", "label", "notification", "other"]
    intent: str
    target_tone: str
    length_reasoning: str
    placeholders: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)


class TranslationDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    translations: dict[str, str]


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_code: str
    issue: str
    action: str


class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    translations: dict[str, str]
    issues: list[ReviewIssue] = Field(default_factory=list)
    summary: str
