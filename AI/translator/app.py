from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

# Allow running `streamlit run translator/app.py` from outside the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from translator.agent import LocalizationAgent, MissingAPIKeyError
from translator.config import (
    DEFAULT_MODEL,
    SCENE_PRESETS,
    TARGET_LANGUAGES,
    derive_max_chars,
    language_labels,
    parse_glossary_text,
    resolve_tone_style,
    style_profile_options,
)
from translator.ui_helpers import adaptation_rows, metric_rows

st.set_page_config(page_title="Localization Agent Demo", layout="wide")


def _status_label(status: str) -> str:
    if status == "ok":
        return "OK"
    if status == "tight":
        return "Tight"
    return "Over"


st.title("Localization Agent Demo")
st.caption("Analyze -> Translate -> Review -> Evaluate")

with st.sidebar:
    st.subheader("Control Panel")
    scene = st.selectbox("场景", list(SCENE_PRESETS.keys()), index=0)
    style_profile = st.selectbox("风格预设", style_profile_options(), index=0)
    custom_tone = st.text_input("额外语气要求", value="")
    tone = resolve_tone_style(style_profile, custom_tone)
    with st.expander("当前风格约束"):
        st.write(tone)
    max_words = st.slider(
        "长度上限（空格分词语言）",
        min_value=4,
        max_value=20,
        value=SCENE_PRESETS[scene].default_max_words,
    )
    model_name = st.text_input("模型", value=DEFAULT_MODEL)
    st.caption(f"CJK/泰语字符上限约为 {derive_max_chars(scene, max_words)}")
    with st.expander("可选术语库 JSON"):
        glossary_text = st.text_area(
            "格式：{\"登录\": {\"en\": \"Sign in\"}}",
            height=180,
            value="",
        )
    with st.expander("目标语言"):
        st.write("\n".join(language_labels()))

left_col, right_col = st.columns([1.05, 1.35], gap="large")

with left_col:
    text = st.text_area(
        "中文文案",
        value="登录",
        height=120,
        placeholder="输入需要本地化的中文 UI 文案",
    )
    context = st.text_area(
        "上下文",
        value="登录页主按钮，点击后进入账号体系。",
        height=160,
        placeholder="描述这个文案出现在哪里、用户正在做什么。",
    )
    run = st.button("生成 13 种语言", type="primary", use_container_width=True)

if run:
    try:
        custom_glossary = parse_glossary_text(glossary_text)
        agent = LocalizationAgent(model=model_name)
        with st.spinner("Agent 正在分析、翻译、复核、评估..."):
            result = agent.localize(
                text=text,
                context=context,
                scene=scene,
                tone=tone,
                max_words=max_words,
                custom_glossary=custom_glossary,
            )
        st.session_state["result"] = result.to_dict()
    except json.JSONDecodeError as exc:
        st.error(f"术语库 JSON 解析失败：{exc.msg}")
    except MissingAPIKeyError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"生成失败：{exc}")

result_payload = st.session_state.get("result")

with right_col:
    if result_payload:
        result_tabs = st.tabs(["输出", "评估", "JSON", "Workflow"])

        with result_tabs[0]:
            rows = []
            length_index = {
                item["language_code"]: item
                for item in result_payload["length_reports"]
            }
            for language in TARGET_LANGUAGES:
                report = length_index[language.code]
                rows.append(
                    {
                        "language": f"{language.code} · {language.native_name}",
                        "translation": result_payload["translations"][language.code],
                        "length": f'{report["used"]}/{report["limit"]} {report["measure"]}',
                        "status": _status_label(report["status"]),
                    }
                )
            st.dataframe(rows, use_container_width=True, hide_index=True)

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

        with result_tabs[2]:
            st.download_button(
                "下载 JSON",
                data=json.dumps(result_payload, ensure_ascii=False, indent=2),
                file_name="localization-output.json",
                mime="application/json",
                use_container_width=True,
            )
            st.json(result_payload)

        with result_tabs[3]:
            workflow_cols = st.columns(2, gap="large")
            with workflow_cols[0]:
                st.subheader("Step 1 · Analysis")
                st.json(result_payload["analysis"])
            with workflow_cols[1]:
                st.subheader("Step 3 · Review")
                if result_payload["issues"]:
                    st.json(result_payload["issues"])
                else:
                    st.info("本次审校没有返回显式问题。")
            st.subheader("Length Check")
            st.json(result_payload["length_reports"])
    else:
        st.info("左侧输入中文文案和上下文后，点击按钮生成多语言结果。")
