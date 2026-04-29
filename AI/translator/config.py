from __future__ import annotations

import json
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class LanguageSpec:
    code: str
    label: str
    native_name: str
    length_mode: str


@dataclass(frozen=True)
class ScenePreset:
    label: str
    description: str
    default_max_words: int
    default_max_chars: int


TARGET_LANGUAGES = [
    LanguageSpec("en", "English", "English", "words"),
    LanguageSpec("ja", "Japanese", "日本語", "chars"),
    LanguageSpec("ko", "Korean", "한국어", "chars"),
    LanguageSpec("fr", "French", "Français", "words"),
    LanguageSpec("es", "Spanish", "Español", "words"),
    LanguageSpec("de", "German", "Deutsch", "words"),
    LanguageSpec("it", "Italian", "Italiano", "words"),
    LanguageSpec("pt", "Portuguese", "Português", "words"),
    LanguageSpec("ru", "Russian", "Русский", "words"),
    LanguageSpec("ar", "Arabic", "العربية", "words"),
    LanguageSpec("hi", "Hindi", "हिन्दी", "words"),
    LanguageSpec("id", "Indonesian", "Bahasa Indonesia", "words"),
    LanguageSpec("th", "Thai", "ไทย", "chars"),
]


LANGUAGE_INDEX = {language.code: language for language in TARGET_LANGUAGES}

SCENE_PRESETS = {
    "按钮": ScenePreset(
        label="按钮",
        description="移动端按钮或 CTA，要求简洁、直接、可点击。",
        default_max_words=6,
        default_max_chars=18,
    ),
    "提示": ScenePreset(
        label="提示",
        description="轻提示、引导文案或说明文案，强调清晰与友好。",
        default_max_words=12,
        default_max_chars=36,
    ),
    "错误": ScenePreset(
        label="错误",
        description="错误信息或阻断提示，需要明确问题并保留行动指向。",
        default_max_words=14,
        default_max_chars=40,
    ),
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
}


DEFAULT_TONE = "友好、简洁、产品化"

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


def resolve_model_name(explicit_model: str | None = None) -> str:
    deepseek_model = os.getenv("DEEPSEEK_MODEL")
    deepseek_enabled = os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_BASE_URL")
    return (
        explicit_model
        or os.getenv("MODEL_NAME")
        or (deepseek_model if deepseek_enabled else None)
        or os.getenv("OPENAI_MODEL")
        or deepseek_model
        or "gpt-4.1"
    )


def _is_deepseek_base_url(base_url: str | None) -> bool:
    return bool(base_url and "deepseek" in base_url.lower())


def resolve_api_key(
    explicit_api_key: str | None = None,
    explicit_base_url: str | None = None,
) -> str | None:
    if explicit_api_key:
        return explicit_api_key

    configured_base_url = (
        explicit_base_url
        or os.getenv("DEEPSEEK_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
    )
    if _is_deepseek_base_url(configured_base_url):
        return os.getenv("DEEPSEEK_API_KEY")

    deepseek_enabled = os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_BASE_URL")
    return (
        (os.getenv("DEEPSEEK_API_KEY") if deepseek_enabled else None)
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
    )


def resolve_base_url(explicit_base_url: str | None = None) -> str | None:
    deepseek_enabled = os.getenv("DEEPSEEK_API_KEY") or os.getenv("DEEPSEEK_BASE_URL")
    return (
        explicit_base_url
        or (os.getenv("DEEPSEEK_BASE_URL") if deepseek_enabled else None)
        or os.getenv("OPENAI_BASE_URL")
        or os.getenv("DEEPSEEK_BASE_URL")
    )


DEFAULT_MODEL = resolve_model_name()

DEFAULT_GLOSSARY = {
    "登录": {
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
    "注册": {
        "en": "Sign up",
        "ja": "新規登録",
        "ko": "회원가입",
        "fr": "S'inscrire",
        "es": "Crear cuenta",
        "de": "Registrieren",
        "it": "Registrati",
        "pt": "Criar conta",
        "ru": "Регистрация",
        "ar": "إنشاء حساب",
        "hi": "साइन अप",
        "id": "Daftar",
        "th": "สมัครสมาชิก",
    },
    "继续": {
        "en": "Continue",
        "ja": "続行",
        "ko": "계속",
        "fr": "Continuer",
        "es": "Continuar",
        "de": "Weiter",
        "it": "Continua",
        "pt": "Continuar",
        "ru": "Продолжить",
        "ar": "متابعة",
        "hi": "जारी रखें",
        "id": "Lanjutkan",
        "th": "ดำเนินการต่อ",
    },
}


def parse_glossary_text(raw_text: str) -> dict[str, dict[str, str]]:
    if not raw_text.strip():
        return {}

    data = json.loads(raw_text)
    if not isinstance(data, dict):
        raise ValueError("术语库必须是 JSON 对象。")

    parsed: dict[str, dict[str, str]] = {}
    for source_term, translations in data.items():
        if not isinstance(source_term, str) or not source_term.strip():
            raise ValueError("术语库 key 必须是非空字符串。")
        if not isinstance(translations, dict):
            raise ValueError(f"术语 `{source_term}` 的值必须是语言映射对象。")

        parsed[source_term.strip()] = {}
        for language_code, target_text in translations.items():
            if language_code not in LANGUAGE_INDEX:
                raise ValueError(f"术语 `{source_term}` 使用了不支持的语言 `{language_code}`。")
            if not isinstance(target_text, str) or not target_text.strip():
                raise ValueError(f"术语 `{source_term}` 的 `{language_code}` 必须是非空字符串。")
            parsed[source_term.strip()][language_code] = target_text.strip()

    return parsed


def merge_glossaries(custom_glossary: dict[str, dict[str, str]] | None) -> dict[str, dict[str, str]]:
    merged = {
        source_term: targets.copy()
        for source_term, targets in DEFAULT_GLOSSARY.items()
    }

    if not custom_glossary:
        return merged

    for source_term, targets in custom_glossary.items():
        merged.setdefault(source_term, {})
        merged[source_term].update(targets)

    return merged


def derive_max_chars(scene_key: str, max_words: int) -> int:
    preset = SCENE_PRESETS[scene_key]
    scale = max_words / preset.default_max_words
    return max(10, round(preset.default_max_chars * scale))


def language_labels() -> list[str]:
    return [f"{item.code} · {item.native_name}" for item in TARGET_LANGUAGES]
