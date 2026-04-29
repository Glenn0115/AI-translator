import json
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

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


def test_load_glossary_file_reads_utf8_json():
    glossary_path = Path("tests") / f".tmp_glossary_{uuid4().hex}.json"
    try:
        glossary_path.write_text(
            json.dumps({"登录": {"en": "Sign in"}}, ensure_ascii=False),
            encoding="utf-8",
        )

        assert load_glossary_file(str(glossary_path)) == {"登录": {"en": "Sign in"}}
    finally:
        glossary_path.unlink(missing_ok=True)


def test_load_glossary_file_none_returns_empty_dict():
    assert load_glossary_file(None) == {}


def test_importing_cli_helpers_does_not_eagerly_import_agent():
    script = (
        "import sys; "
        "from translator.ss import build_parser, load_glossary_file; "
        "print('translator.agent' in sys.modules, 'translator.config' in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == "False False"


def test_module_help_lists_cli_options_without_running_agent():
    result = subprocess.run(
        [sys.executable, "-m", "translator.ss", "--help"],
        check=True,
        capture_output=True,
        text=True,
    )

    assert "--api-key" in result.stdout
    assert "--base-url" in result.stdout
    assert "--glossary-file" in result.stdout
    assert "--output" in result.stdout


def test_package_lazy_exports_still_support_agent_import():
    script = "from translator import LocalizationAgent; print(LocalizationAgent.__name__)"
    result = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == "LocalizationAgent"
