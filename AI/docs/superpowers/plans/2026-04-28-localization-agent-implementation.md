# Localization Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the existing localization demo into a stronger portfolio-ready AI internationalization system with style presets, evaluation metrics, UI adaptation advice, CLI ergonomics, and DeepSeek smoke verification.

**Architecture:** Keep the current `Analyze -> Translate -> Review` flow in `translator.agent` and add deterministic evaluation after the review step. Keep model calls behind the existing OpenAI-compatible client, so DeepSeek remains a configuration choice rather than a separate provider path. UI and CLI should consume the same `LocalizationResult.to_dict()` payload.

**Tech Stack:** Python 3.13, OpenAI Python SDK compatible with DeepSeek Chat Completions, Pydantic v2, Streamlit, python-dotenv, pytest.

---

## File Structure

- Modify `requirements.txt`: add `pytest` for focused unit tests.
- Modify `translator/config.py`: add more scene presets, style profiles, and helpers for resolving tone text.
- Modify `translator/prompts.py`: include scene descriptions and stronger style constraints in prompts.
- Create `translator/evaluator.py`: compute semantic accuracy, user understanding, consistency, glossary hit rate, RTL notes, and length adaptation notes without another model call.
- Modify `translator/agent.py`: attach evaluation output to `LocalizationResult`.
- Create `translator/ui_helpers.py`: keep Streamlit rendering helpers testable outside Streamlit.
- Modify `translator/app.py`: expose style presets and add an evaluation tab.
- Modify `translator/ss.py`: add parser helper, API/base URL overrides, glossary file input, and optional output file writing.
- Create `tests/test_config.py`: verify style and scene helpers.
- Create `tests/test_evaluator.py`: verify metric and adaptation output.
- Create `tests/test_agent_payload.py`: verify result serialization includes evaluation.
- Create `tests/test_ui_helpers.py`: verify UI row formatting.
- Create `tests/test_cli.py`: verify CLI parsing and glossary loading.
- Modify `README.md`: document evaluation output, style presets, CLI options, and DeepSeek verification command.

---

### Task 1: Style Profiles And Scene Presets

**Files:**
- Modify: `requirements.txt`
- Modify: `translator/config.py`
- Modify: `translator/prompts.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Add pytest dependency**

Append this exact line to `requirements.txt`:

```text
pytest>=8.0.0
```

- [ ] **Step 2: Write failing config tests**

Create `tests/test_config.py`:

```python
from translator.config import (
    SCENE_PRESETS,
    STYLE_PROFILES,
    derive_max_chars,
    resolve_tone_style,
    style_profile_options,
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
```

- [ ] **Step 3: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_config.py -q
```

Expected: FAIL because `STYLE_PROFILES`, `resolve_tone_style`, and `style_profile_options` do not exist yet.

- [ ] **Step 4: Implement config helpers**

In `translator/config.py`, extend `SCENE_PRESETS` with these entries after the existing `"错误"` preset:

```python
    "标签": ScenePreset(
        label="标签",
        description="表单标签、导航标签或信息字段名，要求短、稳定、易扫描。",
        default_max_words=5,
        default_max_chars=16,
    ),
    "通知": ScenePreset(
        label="通知",
        description="系统通知、状态反馈或轻量消息，要求自然、清楚、不过度打扰。",
        default_max_words=16,
        default_max_chars=48,
    ),
```

Add this block below `DEFAULT_TONE`:

```python
STYLE_PROFILES = {
    "产品默认": "友好、简洁、产品化。优先使用真实 App 中常见的自然表达，避免解释腔。",
    "专业可信": "专业、克制、可信赖。适合账号、安全、支付、隐私和企业工具场景。",
    "轻松鼓励": "轻松、鼓励、年轻化。适合成长、社区、内容消费和引导类场景。",
    "正式明确": "正式、明确、低情绪化。适合法务、合规、系统状态和高风险提醒。",
}


def style_profile_options() -> list[str]:
    return list(STYLE_PROFILES.keys())


def resolve_tone_style(profile_name: str, custom_tone: str = "") -> str:
    profile = STYLE_PROFILES.get(profile_name, STYLE_PROFILES["产品默认"])
    custom = custom_tone.strip()
    if not custom:
        return profile
    return f"{profile} 额外风格要求：{custom}"
```

- [ ] **Step 5: Strengthen prompt context**

In `translator/prompts.py`, update all three prompt builders to include the scene description next to `scene_label`. First change the imports:

```python
from translator.config import SCENE_PRESETS, TARGET_LANGUAGES
```

In each builder, add this local variable before the returned f-string:

```python
    scene_description = SCENE_PRESETS[scene_label].description
```

Then replace each occurrence of:

```text
场景：{scene_label}
目标语气：{tone}
```

with:

```text
场景：{scene_label}
场景说明：{scene_description}
目标语气与风格：{tone}
```

- [ ] **Step 6: Run tests**

Run:

```powershell
python -m pytest tests/test_config.py -q
```

Expected: PASS.

- [ ] **Step 7: Commit**

Run:

```powershell
git add requirements.txt translator/config.py translator/prompts.py tests/test_config.py
git commit -m "feat: add localization style profiles"
```

Expected: commit succeeds. If the local machine still lacks `git`, record `git unavailable in shell` in the implementation notes and continue without reverting files.

---

### Task 2: Deterministic Evaluation Engine

**Files:**
- Create: `translator/evaluator.py`
- Test: `tests/test_evaluator.py`

- [ ] **Step 1: Write failing evaluator tests**

Create `tests/test_evaluator.py`:

```python
from translator.evaluator import build_evaluation_report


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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_evaluator.py -q
```

Expected: FAIL because `translator.evaluator` does not exist.

- [ ] **Step 3: Create evaluator module**

Create `translator/evaluator.py`:

```python
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Mapping


RTL_LANGUAGE_CODES = {"ar"}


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
    source_text: str,
    translations: Mapping[str, str],
    glossary: Mapping[str, Mapping[str, str]],
) -> float:
    expected = glossary.get(source_text.strip())
    if not expected:
        return 1.0

    checked = 0
    hits = 0
    for language_code, target_text in expected.items():
        if language_code not in translations:
            continue
        checked += 1
        if translations[language_code].strip() == target_text.strip():
            hits += 1

    if checked == 0:
        return 1.0
    return _clamp(hits / checked)


def _consistency(
    source_text: str,
    translations: Mapping[str, str],
    glossary: Mapping[str, Mapping[str, str]],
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
    return [
        {"code": str(item["language_code"]), "status": str(item["status"])}
        for item in length_reports
        if item.get("status") in {"tight", "over_limit"}
    ]


def _rtl_languages(translations: Mapping[str, str]) -> list[str]:
    return [code for code in translations if code in RTL_LANGUAGE_CODES]


def _adaptation_notes(
    length_reports: list[dict[str, Any]],
    translations: Mapping[str, str],
    glossary_hit_rate: float,
) -> list[str]:
    notes: list[str] = []
    over_limit = [item for item in length_reports if item.get("status") == "over_limit"]
    tight = [item for item in length_reports if item.get("status") == "tight"]

    if over_limit:
        codes = ", ".join(str(item["language_code"]) for item in over_limit)
        notes.append(f"长度适配：{codes} 超出限制，建议提供短文案备选或检查 UI 容器宽度。")
    if tight:
        codes = ", ".join(str(item["language_code"]) for item in tight)
        notes.append(f"长度适配：{codes} 接近上限，发布前建议在真实界面预览。")
    if _rtl_languages(translations):
        notes.append("布局适配：阿拉伯语为 RTL，需要检查文本方向、图标顺序和左右边距。")
    if glossary_hit_rate < 1.0:
        notes.append("一致性适配：术语库未完全命中，建议人工复核品牌词和高频功能名。")
    if not notes:
        notes.append("当前结果无明显长度、RTL 或术语一致性风险。")

    return notes


def build_evaluation_report(
    source_text: str,
    translations: Mapping[str, str],
    issues: list[Any],
    length_reports: list[Any],
    glossary: Mapping[str, Mapping[str, str]],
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
```

- [ ] **Step 4: Run evaluator tests**

Run:

```powershell
python -m pytest tests/test_evaluator.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add translator/evaluator.py tests/test_evaluator.py
git commit -m "feat: add localization evaluation report"
```

Expected: commit succeeds. If `git` is unavailable, record that fact and continue.

---

### Task 3: Attach Evaluation To Agent Output

**Files:**
- Modify: `translator/agent.py`
- Test: `tests/test_agent_payload.py`

- [ ] **Step 1: Write failing payload test**

Create `tests/test_agent_payload.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_agent_payload.py -q
```

Expected: FAIL because `LocalizationResult` has no `evaluation` field.

- [ ] **Step 3: Integrate evaluator in agent**

In `translator/agent.py`, add this import:

```python
from translator.evaluator import build_evaluation_report
```

Add this field to `LocalizationResult` after `glossary`:

```python
    evaluation: dict[str, Any]
```

In `LocalizationResult.to_dict()`, add this key after `"glossary": self.glossary,`:

```python
            "evaluation": self.evaluation,
```

In `LocalizationAgent.localize()`, add this block after `final_length_reports` is built:

```python
        evaluation = build_evaluation_report(
            source_text=cleaned_text,
            translations=final_translations,
            issues=review.issues,
            length_reports=final_length_reports,
            glossary=glossary,
        )
```

Then add this argument to the returned `LocalizationResult`:

```python
            evaluation=evaluation,
```

- [ ] **Step 4: Run payload and evaluator tests**

Run:

```powershell
python -m pytest tests/test_agent_payload.py tests/test_evaluator.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

Run:

```powershell
git add translator/agent.py tests/test_agent_payload.py
git commit -m "feat: include evaluation in localization output"
```

Expected: commit succeeds. If `git` is unavailable, record that fact and continue.

---

### Task 4: Streamlit Evaluation UI

**Files:**
- Create: `translator/ui_helpers.py`
- Modify: `translator/app.py`
- Test: `tests/test_ui_helpers.py`

- [ ] **Step 1: Write failing UI helper tests**

Create `tests/test_ui_helpers.py`:

```python
from translator.ui_helpers import adaptation_rows, metric_rows


def test_metric_rows_convert_scores_to_percentages():
    rows = metric_rows(
        {
            "metrics": [
                {
                    "key": "semantic_accuracy",
                    "label": "语义准确率",
                    "score": 0.94,
                    "rationale": "审校问题较少",
                }
            ]
        }
    )

    assert rows == [
        {
            "metric": "语义准确率",
            "score": "94%",
            "rationale": "审校问题较少",
        }
    ]


def test_adaptation_rows_preserve_note_order():
    rows = adaptation_rows({"adaptation_notes": ["检查 RTL", "检查长度"]})

    assert rows == [{"item": 1, "note": "检查 RTL"}, {"item": 2, "note": "检查长度"}]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_ui_helpers.py -q
```

Expected: FAIL because `translator.ui_helpers` does not exist.

- [ ] **Step 3: Create UI helpers**

Create `translator/ui_helpers.py`:

```python
from __future__ import annotations

from typing import Any


def metric_rows(evaluation: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for metric in evaluation.get("metrics", []):
        score = round(float(metric.get("score", 0)) * 100)
        rows.append(
            {
                "metric": str(metric.get("label", metric.get("key", ""))),
                "score": f"{score}%",
                "rationale": str(metric.get("rationale", "")),
            }
        )
    return rows


def adaptation_rows(evaluation: dict[str, Any]) -> list[dict[str, str | int]]:
    return [
        {"item": index, "note": str(note)}
        for index, note in enumerate(evaluation.get("adaptation_notes", []), start=1)
    ]
```

- [ ] **Step 4: Run UI helper tests**

Run:

```powershell
python -m pytest tests/test_ui_helpers.py -q
```

Expected: PASS.

- [ ] **Step 5: Add style controls and evaluation tab**

In `translator/app.py`, update imports from `translator.config` to include:

```python
    STYLE_PROFILES,
    resolve_tone_style,
    style_profile_options,
```

Add this import:

```python
from translator.ui_helpers import adaptation_rows, metric_rows
```

In the sidebar, replace the current `tone = st.text_input("语气", value=DEFAULT_TONE)` with:

```python
    style_profile = st.selectbox("风格预设", style_profile_options(), index=0)
    custom_tone = st.text_input("额外语气要求", value="")
    tone = resolve_tone_style(style_profile, custom_tone or DEFAULT_TONE)
    with st.expander("当前风格约束"):
        st.write(tone)
```

Replace:

```python
        result_tabs = st.tabs(["输出", "JSON", "Workflow"])
```

with:

```python
        result_tabs = st.tabs(["输出", "评估", "JSON", "Workflow"])
```

Insert this block after the existing output tab block and before the JSON tab block:

```python
        with result_tabs[1]:
            evaluation = result_payload.get("evaluation", {})
            st.subheader("Quality Metrics")
            st.dataframe(metric_rows(evaluation), use_container_width=True, hide_index=True)

            st.subheader("Adaptation Notes")
            st.dataframe(adaptation_rows(evaluation), use_container_width=True, hide_index=True)

            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Glossary Hit Rate", f"{round(evaluation.get('glossary_hit_rate', 0) * 100)}%")
            col_b.metric("Length Risks", len(evaluation.get("length_risk_languages", [])))
            col_c.metric("RTL Languages", len(evaluation.get("rtl_languages", [])))
```

Because a new tab was inserted, change the remaining tab indexes:

```python
        with result_tabs[2]:
```

for JSON and:

```python
        with result_tabs[3]:
```

for Workflow.

- [ ] **Step 6: Run helper tests**

Run:

```powershell
python -m pytest tests/test_ui_helpers.py -q
```

Expected: PASS.

- [ ] **Step 7: Compile app**

Run:

```powershell
python -m compileall translator
```

Expected: command completes with no syntax errors.

- [ ] **Step 8: Commit**

Run:

```powershell
git add translator/app.py translator/ui_helpers.py tests/test_ui_helpers.py
git commit -m "feat: show localization evaluation in ui"
```

Expected: commit succeeds. If `git` is unavailable, record that fact and continue.

---

### Task 5: CLI DeepSeek Ergonomics

**Files:**
- Modify: `translator/ss.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write failing CLI tests**

Create `tests/test_cli.py`:

```python
import json

from translator.ss import build_parser, load_glossary_file


def test_build_parser_accepts_deepseek_overrides():
    parser = build_parser()
    args = parser.parse_args(
        [
            "登录",
            "--context",
            "登录页主按钮",
            "--scene",
            "按钮",
            "--model",
            "deepseek-chat",
            "--api-key",
            "sk-test",
            "--base-url",
            "https://api.deepseek.com",
        ]
    )

    assert args.text == "登录"
    assert args.model == "deepseek-chat"
    assert args.api_key == "sk-test"
    assert args.base_url == "https://api.deepseek.com"


def test_load_glossary_file_reads_utf8_json(tmp_path):
    glossary_path = tmp_path / "glossary.json"
    glossary_path.write_text(
        json.dumps({"登录": {"en": "Sign in"}}, ensure_ascii=False),
        encoding="utf-8",
    )

    assert load_glossary_file(str(glossary_path)) == {"登录": {"en": "Sign in"}}
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_cli.py -q
```

Expected: FAIL because `build_parser` and `load_glossary_file` do not exist.

- [ ] **Step 3: Refactor CLI**

Replace the body of `translator/ss.py` with:

```python
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running `python translator/ss.py ...` from outside the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from translator.agent import LocalizationAgent
from translator.config import DEFAULT_TONE, SCENE_PRESETS, parse_glossary_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Localization Agent CLI")
    parser.add_argument("text", help="需要翻译的中文文案")
    parser.add_argument("--context", default="", help="文案上下文")
    parser.add_argument("--scene", default="按钮", choices=list(SCENE_PRESETS.keys()))
    parser.add_argument("--tone", default=DEFAULT_TONE)
    parser.add_argument("--max-words", type=int, default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--api-key", default=None, help="覆盖环境变量中的 API Key")
    parser.add_argument("--base-url", default=None, help="覆盖环境变量中的兼容 API Base URL")
    parser.add_argument("--glossary-file", default=None, help="UTF-8 JSON 术语库文件路径")
    parser.add_argument("--output", default=None, help="将结果写入指定 JSON 文件")
    return parser


def load_glossary_file(path: str | None) -> dict[str, dict[str, str]]:
    if not path:
        return {}
    raw_text = Path(path).read_text(encoding="utf-8")
    return parse_glossary_text(raw_text)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    custom_glossary = load_glossary_file(args.glossary_file)
    agent = LocalizationAgent(
        model=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
    )
    result = agent.localize(
        text=args.text,
        context=args.context,
        scene=args.scene,
        tone=args.tone,
        max_words=args.max_words,
        custom_glossary=custom_glossary,
    )
    output = result.to_json()

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
    else:
        print(output)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run CLI tests**

Run:

```powershell
python -m pytest tests/test_cli.py -q
```

Expected: PASS.

- [ ] **Step 5: Run CLI help**

Run:

```powershell
python -m translator.ss --help
```

Expected: output includes `--api-key`, `--base-url`, `--glossary-file`, and `--output`.

- [ ] **Step 6: Commit**

Run:

```powershell
git add translator/ss.py tests/test_cli.py
git commit -m "feat: improve localization cli configuration"
```

Expected: commit succeeds. If `git` is unavailable, record that fact and continue.

---

### Task 6: README And DeepSeek Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update README capability list**

In `README.md`, under `MVP 覆盖点`, add these bullets:

```markdown
- 风格预设：产品默认、专业可信、轻松鼓励、正式明确
- 质量评估：语义准确率、用户理解度、一致性指标
- 多语言适配建议：长度风险、RTL 语言、术语命中率
```

- [ ] **Step 2: Update CLI documentation**

In the CLI section of `README.md`, add this command:

```bash
python -m translator.ss "保存失败" \
  --context "用户编辑资料后点击保存，接口失败时的 Toast" \
  --scene "错误" \
  --model deepseek-chat \
  --base-url https://api.deepseek.com \
  --glossary-file glossary.json \
  --output localization-output.json
```

- [ ] **Step 3: Add DeepSeek smoke verification section**

Append this section to `README.md`:

```markdown
## DeepSeek 验证命令

配置环境变量后，可用以下命令验证真实模型调用：

```powershell
$env:DEEPSEEK_API_KEY="your_deepseek_api_key"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-chat"
python -m translator.ss "登录" --context "登录页主按钮，点击后进入账号体系。" --scene "按钮"
```

期望输出：

- `input.model` 为 `deepseek-chat`
- `translations` 包含全部 13 个语言代码
- `evaluation.metrics` 包含语义准确率、用户理解度和一致性指标
- `evaluation.adaptation_notes` 返回长度、RTL 或术语一致性建议
```

- [ ] **Step 4: Run full test suite**

Run:

```powershell
python -m pytest -q
```

Expected: all tests PASS.

- [ ] **Step 5: Compile source**

Run:

```powershell
python -m compileall translator
```

Expected: command completes with no syntax errors.

- [ ] **Step 6: Run DeepSeek smoke test after API is provided**

Run after setting the real key:

```powershell
$env:DEEPSEEK_API_KEY="provided_key"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-chat"
python -m translator.ss "登录" --context "登录页主按钮，点击后进入账号体系。" --scene "按钮"
```

Expected: JSON output includes `input`, `analysis`, `translations`, `issues`, `length_reports`, `glossary`, and `evaluation`. The `translations` object contains `en`, `ja`, `ko`, `fr`, `es`, `de`, `it`, `pt`, `ru`, `ar`, `hi`, `id`, and `th`.

- [ ] **Step 7: Commit**

Run:

```powershell
git add README.md
git commit -m "docs: document localization evaluation workflow"
```

Expected: commit succeeds. If `git` is unavailable, record that fact and continue.

---

## Self-Review

Spec coverage:

- AI Agent 工作流: covered by Tasks 2 and 3, building evaluation after the existing analyze/translate/review flow.
- Prompt 策略和上下文约束: covered by Task 1, adding scene descriptions and stronger style context.
- Glossary and Tone & Style: covered by Tasks 1, 2, and 4.
- 翻译结果评估体系: covered by Tasks 2, 3, and 4.
- 多语言适配策略: covered by Tasks 2 and 4 through length risk, RTL, glossary hit rate, and adaptation notes.
- DeepSeek 调用: covered by Tasks 5 and 6 through CLI overrides and smoke verification.

Placeholder scan:

- No red-flag placeholder tokens or open-ended test instructions are present.
- Each code-changing task includes concrete code or exact replacement instructions.

Type consistency:

- `LocalizationResult.evaluation` is a `dict[str, Any]` returned by `build_evaluation_report`.
- `metric_rows()` and `adaptation_rows()` consume the same evaluation dict serialized by `LocalizationResult.to_dict()`.
- CLI `load_glossary_file()` returns the same custom glossary type expected by `LocalizationAgent.localize()`.

---

## Execution Choice

Plan complete and saved to `docs/superpowers/plans/2026-04-28-localization-agent-implementation.md`. Two execution options:

1. **Subagent-Driven (recommended)** - dispatch a fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** - execute tasks in this session using executing-plans, batch execution with checkpoints.

Which approach?
