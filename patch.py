#!/usr/bin/env python3
"""将 overrides.toml 中的自定义翻译合并到上游 db.text.json / db.html.json 中。"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

ALLOWED_ENTRY_KEYS = {"name", "intro", "links"}

# 仅剥离上游译名中的装饰性 Emoji（含肤色修饰符、变体选择符、ZWJ 性别组合及 ⚢/⚣），
# 保留作品名/社团名/画师名中的常规符号（☆、★、♡、♥、♪、独立 ♂/♀、几何图形等）。
_EMOJI_UNIT = (
    r"(?:[\U0001F000-\U0001FAFF\u231A-\u231B\u23F0-\u23F3\u26A2\u26A3\u270F\u2744]"
    r"[\U0001F3FB-\U0001F3FF]?\uFE0F?)"
)
_DECORATIVE_EMOJI_RE = re.compile(
    rf"{_EMOJI_UNIT}(?:\u200D(?:{_EMOJI_UNIT}|[\u2640\u2642]\uFE0F?))*"
)


def strip_decorative_emoji(text: str) -> str:
    """剥离译名中的装饰性 Emoji 并清理首尾空白。"""
    return _DECORATIVE_EMOJI_RE.sub("", text).strip()


def strip_decorative_emojis(db: dict[str, Any]) -> int:
    """原地清理全库所有词条 name 中的装饰性 Emoji，返回发生变化的条数。"""
    cleaned_count = 0
    for ns_entry in db.get("data", []):
        ns_data: dict[str, dict[str, Any]] = ns_entry.get("data", {})
        for entry in ns_data.values():
            name = entry.get("name")
            if isinstance(name, str):
                cleaned = strip_decorative_emoji(name)
                if cleaned and cleaned != name:
                    entry["name"] = cleaned
                    cleaned_count += 1
    return cleaned_count


def apply_overrides(db: dict[str, Any], overrides: dict[str, Any]) -> tuple[int, int]:
    """原地将 overrides 合并进 db，返回 (覆盖条数, 新增条数)。"""
    namespaces = {item["namespace"]: item for item in db.get("data", [])}
    updated = 0
    added = 0

    for namespace, tags in overrides.items():
        if not isinstance(tags, dict):
            raise ValueError(f"namespace '{namespace}' 对应的值必须是表（table）")
        if namespace not in namespaces:
            valid = ", ".join(sorted(namespaces))
            raise ValueError(f"未知的 namespace: '{namespace}'（可选：{valid}）")

        ns_entry = namespaces[namespace]
        ns_data: dict[str, dict[str, Any]] = ns_entry["data"]

        for tag, spec in tags.items():
            if isinstance(spec, str):
                patch = {"name": spec}
            elif isinstance(spec, dict):
                unknown = set(spec) - ALLOWED_ENTRY_KEYS
                if unknown:
                    raise ValueError(
                        f"[{namespace}.{tag}] 包含未知字段: {', '.join(sorted(unknown))}"
                    )
                if not all(isinstance(v, str) for v in spec.values()):
                    raise ValueError(f"[{namespace}.{tag}] 所有字段值必须为字符串")
                patch = spec
            else:
                raise ValueError(f"[{namespace}.{tag}] 的值必须是字符串或表")

            if tag in ns_data:
                ns_data[tag].update(patch)
                updated += 1
            else:
                if "name" not in patch or not patch["name"]:
                    raise ValueError(f"[{namespace}.{tag}] 新增标签时必须提供非空 name")
                ns_data[tag] = {
                    "name": patch["name"],
                    "intro": patch.get("intro", ""),
                    "links": patch.get("links", ""),
                }
                added += 1

        ns_entry["count"] = len(ns_data)

    return updated, added


def main() -> int:
    parser = argparse.ArgumentParser(
        description="将自定义翻译覆盖表合并进 EhTagTranslation 的 db.text.json / db.html.json"
    )
    parser.add_argument(
        "--input", required=True, type=Path, help="上游 db.text.json / db.html.json 路径"
    )
    parser.add_argument(
        "--overrides", default=Path("overrides.toml"), type=Path, help="覆盖表 TOML 路径"
    )
    parser.add_argument(
        "--output", required=True, type=Path, help="输出 db.text.json / db.html.json 路径"
    )
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8") as f:
        db = json.load(f)

    with args.overrides.open("rb") as f:
        overrides = tomllib.load(f)

    cleaned = strip_decorative_emojis(db)
    updated, added = apply_overrides(db, overrides)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, separators=(",", ":"))

    print(
        f"合并完成：清理 Emoji {cleaned} 条，覆盖 {updated} 条，新增 {added} 条 -> {args.output}"
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"错误：{exc}", file=sys.stderr)
        raise SystemExit(1)
