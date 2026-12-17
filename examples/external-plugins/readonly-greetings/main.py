"""Readonly Greetings — E16 示例外部插件（只读）。

入口约定（见 docs/plugins/PLUGIN-SDK.md）：
* 调用参数从环境变量 JARVIS_SKILL_PARAMS 读（JSON：{"tool", "params"}）；
* 必须只打印一个 JSON 对象到 stdout；
* 只读自己包目录内的 greetings.json；不联网；不写运行目录之外的文件。
"""

import json
import os
import sys


def main() -> int:
    try:
        call = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except ValueError:
        call = {}
    tool = call.get("tool")
    params = call.get("params") or {}
    if tool != "greet":
        print(json.dumps(
            {"summary": f"未知工具：{tool}", "error": "unknown_tool"},
            ensure_ascii=False))
        return 1
    lang = str(params.get("lang") or "en").lower()
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "greetings.json"), "r", encoding="utf-8") as fh:
        table = json.load(fh)
    greeting = table.get(lang)
    if greeting is None:
        print(json.dumps(
            {"summary": f"不支持的语言：{lang}", "error": "unsupported_lang"},
            ensure_ascii=False))
        return 1
    print(json.dumps(
        {"summary": greeting, "greeting": greeting, "language": lang},
        ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
