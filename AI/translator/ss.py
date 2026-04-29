from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running `python translator/ss.py ...` from outside the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""} and str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def build_parser() -> argparse.ArgumentParser:
    from translator.config import DEFAULT_TONE, SCENE_PRESETS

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

    from translator.config import parse_glossary_text

    raw_text = Path(path).read_text(encoding="utf-8")
    return parse_glossary_text(raw_text)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    from translator.agent import LocalizationAgent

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
