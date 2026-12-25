"""E12 语言覆盖检查：核心页面（工作台 / 审批中心 / 任务总览 / 设置 +
登录与导航壳）的中文文案是否都有 EN。

ui2 是唯一前端权威（FRONTEND-CANON §0）：ui2-clean/index.html 必查
fail-closed。ui2 English 已立项（fe28 词典 + global29 分片D 续批）：
宿主可读段（islands bundle 是 frontend/src 生成物不重复扫）+
懒加载宿主设置 chunk ui2-clean/assets/host-settings.js（present-only，
在位才查、缺席跳过）+ frontend/src 字面量/JSX 文本 + HTML 文本/属性，对照
frontend/src/workbench/locales/en.json 设门——静态串必须有词条、
动态模板参数化后必须有词条、词条值不得含中文。旧 console 只作
回滚面、在位才查（present-only，console 退役步3）：console-src 核心
文件里的中文字符串字面量对照 console/theme/jarvis-i18n.js 的 DICT
（整句）+ FRAGMENTS（拆分节点）+ PATTERNS（带数字/动态值的复合串）；
旧两树整面缺席只标注跳过，在位（含残缺）照查照报。

三类处理：
* 静态串（无 ${}）：必须在 DICT 或 FRAGMENTS 里，否则报缺失、exit 1。
* 动态串（含 ${}）：必须在 DYNAMIC_PATTERNS 里注明对应的 PATTERNS 正则，
  或在 EXCLUDED 里注明排除原因（用户内容/动态值本身），否则报缺失。
* 用户内容（聊天正文、Bot 名、文件名、模型名）不在字面量里，不检查。

用法：venv-v6/bin/python scripts/i18n_coverage.py [--json]
退出码 0 = 核心页面零缺失。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UI2_INDEX = "ui2-clean/index.html"
I18N_JS = ROOT / "console" / "theme" / "jarvis-i18n.js"

#: 核心页面：验收口径的四页 + 登录与导航壳 + 共享组件。
CORE_FILES = [
    "console-src/src/App.tsx",
    "console-src/src/pages/Workbench.tsx",
    "console-src/src/pages/Approvals.tsx",
    "console-src/src/pages/TasksAudit.tsx",
    "console-src/src/pages/Overview.tsx",
    "console-src/src/pages/Settings.tsx",
    "console-src/src/pages/registry.ts",
    "console-src/src/pages/TimezoneForm.tsx",
    "console-src/src/components/MobileNav.tsx",
    "console-src/src/components/HealthBar.tsx",
    "console-src/src/lib/ui.tsx",
    # E14 新增页面与 E11 删除入口：与核心页面同一 EN 门槛。
    "console-src/src/pages/Memory.tsx",
    "console-src/src/pages/MyData.tsx",
]

CJK = re.compile(r"[\u4e00-\u9fff]")
STR = re.compile(r'''"([^"\n]*?)"|'([^'\n]*?)'|`([^`\n]*?)`''')

#: 动态串 → 覆盖它的 PATTERNS 正则（写在 jarvis-i18n.js 里）。
#: 键是源码字面量，值是该模式的中文模板说明（核对用）。
DYNAMIC_PATTERNS = {
    "· 正在回复（已等 ${thinkSecs} 秒）": "· 正在回复（已等 N 秒）",
    "已导出 ${d.entries ?? 0} 条记忆。": "已导出 N 条记忆。",
    "已打开${j.title||\"页面\"}。": "已打开<TITLE>。",
    "每 ${st.idle_timeout_seconds} 秒无操作即锁定": "每 N 秒无操作即锁定",
    "（默认：${def.display_name||def.model||def.name}）": "（默认：<MODEL>）",
    "（默认：${def.display_name||def.upstream_model_id}）": "（默认：<MODEL>）",
    "剩余 ${s} 秒": "剩余 N 秒",
    "剩余约 ${m} 分钟": "剩余约 N 分钟",
    "· 目标：${r.targets.join(\"、\")}": "· 目标：<LIST>",
    "· 由 ${r.created_by} 创建": "· 由 <NAME> 创建",
    "· 运行 ${g.run_id}": "· 运行 <ID>",
    "运行：${a.run.name}（${a.run.status||\"\"}）": "运行：<NAME>（<STATUS>）",
    "命中常驻规则：${a.matched_rule.kind||\"\"}": "命中常驻规则：<KIND>",
    "已按常驻规则处理：批准 ${(d.approved_ids||[]).length} 项，匹配 ${d.matched||0} 项，跳过 ${(d.skipped||[]).length} 项。": "已按常驻规则处理：批准 N 项，匹配 N 项，跳过 N 项。",
    "上传未成功（": "上传未成功（<STATUS>",
    "请求未成功（": "请求未成功（<STATUS>",
    "检查结果：": "检查结果：<RESULT>",
    "运行 ${m.approval.run_id} ·": "运行 <ID> ·",
    "：请先填“": "<LABEL>：请先填“<FIELD>”。",
    "：请先填“": "<LABEL>：请先填“<FIELD>”。",
    "按可撤性：${Object.entries(s.by_reversibility).map(([k,v])=>": "按可撤性：<LIST>",
    "按类型：${Object.entries(s.by_kind).map(([k,v])=>": "按类型：<LIST>",
    '${sel.last_message.role==="user"?"我":"贾维斯"}：${sel.last_message.text}': '最近消息行：我/贾维斯 + 消息文本',
    'Bot 交接：${sel.name} → ${target.name}': '交接标题：Bot 名 → 目标 Bot 名',
    '\\n（图片标注：${an.map((a,i)=>': '图片标注行：编号 + 标注文字（；分隔）',
    '合并自 ${src.name} 与 ${target.name}。': '合并来源：两 Bot 名',
    '已交接给「${target.name}」${d&&d.id?': '交接完成：目标 Bot 名 + 记录号（可选）',
    '已合并为「${merged.name}」，原两个 Bot 已归档（可在侧栏“已归档”里恢复）。': '合并完成：新 Bot 名',
    '语音识别未成功（${r.status}）': '语音识别失败：状态码',
    '决定于 ${new Date(typeof a.decided_at==="number"?a.decided_at*1000:a.decided_at).toLocaleString()}': '决定时间：本地时间串',
    '已委托给 ${to}。${d.receipt||d.message||""}': '委托完成：接手 Bot 名 + 回执/消息',
    '批量处理完成：成功 ${ok} 项${fail?': '批量处理完成：成功数 + 失败数（可选）',
    '批量拒绝要给每项写原因：还有 ${bad.length} 项没写。': '批量拒绝缺原因：剩余项数',
    '由 ${a.decided_by}': '决定人：名字/ID',
    # E5 子批 2
    '${Math.round(ok/total*100)}%（${ok}/${total} 次运行）': '成功率：百分比 + 成功/总运行数',
    '${m.role==="user"?"我":"贾维斯"}：${m.text}': '分享文本行：角色 + 消息文本（用户内容）',
    '删标签 ${t}': '删标签：标签名',
    '朗读未成功（${r.status}）。': '朗读失败：状态码',
    '给「${sel.name}」发消息…': '输入框提示：Bot 名',
    '预览未成功（${r.status}）。': '预览失败：状态码',
    '与「${peer}」同步完成：拉取应用 ${r?.pull_report?.applied??0} 项、冲突 ${r?.pull_report?.conflict_count??0} 项': '同步完成：对端名 + 拉取/冲突数',
    '与「${peer}」同步未成功，请确认对端已开机且地址正确': '同步失败：对端名',
    '排队中 ${d.offline_queue.queued_total??0} 个任务（待执行 ${d.offline_queue.pending??0}、待分配 ${d.offline_queue.pending_assignment??0}），执行中 ${d.offline_queue.running??0} 个；断网关机不丢，同步到另一台可续跑。': '离线队列：排队/待执行/待分配/执行中数',
}

#: 动态串排除：值本身是用户内容/动态值，叠加层不翻译（只翻包它的静态壳，
#: 壳已在上面或 DICT 里）；逐条写原因，勿批量豁免。
EXCLUDED = {
    "\\n（附件：${att.name}）": "附件名是用户文件名（用户内容），不翻译",
    "恢复码（只显示这一次，请离线保存）：\\n": "恢复码提示 + 换行符，静态部分在 DICT（恢复码…）里；此为带 \\n 的拼接片段",
}


def _parse_dict_block(js: str, name: str) -> set:
    """解析 `var NAME = { "k": "v", ... };` 的键集合（值里不含未转义引号）。"""
    m = re.search(r"var " + name + r" = \{(.*?)\n  \};", js, re.S)
    if not m:
        raise SystemExit(f"i18n_coverage: 找不到 {name} 块")
    return set(re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"\s*:', m.group(1)))


def _parse_patterns(js: str) -> list:
    m = re.search(r"var PATTERNS = \[(.*?)\n  \];", js, re.S)
    if not m:
        raise SystemExit("i18n_coverage: 找不到 PATTERNS 块")
    return re.findall(r"/\^(.+?)\$/", m.group(1))


#: JSX 文本子节点里疑似代码的片段（混进 >...< 的表达式残片），不作翻译候选。
_JSX_NOISE = (";", "//", "=>", "&&", "||", "==", "!=", ">=", "<=", "(", ")",
              "[", "]", "`", "$", "+", "*", "?", "=", "\n", "function", "return",
              "const ", "let ", "var ", "import ", "export ")


def extract_cjk_literals(path: Path) -> set:
    src = path.read_text(encoding="utf-8")
    found = set()
    for groups in STR.findall(src):
        for text in groups:
            if text and CJK.search(text):
                found.add(text.strip())
    # JSX 文本子节点：>中文<、>界面语言：…< 之类无引号的渲染文本。
    # {} 表达式会把节点切开（“剩余 {n} 秒”→“剩余 ”、“ 秒”），切开的碎片
    # 由 FRAGMENTS 覆盖；这里只收集，不改 DYNAMIC_PATTERNS 的口径。
    # 文本也可能以 { 结尾（“审批{count>0&&…}”）或以 } 开头（{x}文本<），
    # 三种边界都要抓，否则“审批”这类按钮文案会漏网。
    for m in re.finditer(r">([^<>{}]+)[<{]", src):
        text = m.group(1).strip()
        if not text or not CJK.search(text):
            continue
        if any(noise in text for noise in _JSX_NOISE):
            continue
        found.add(text)
    for m in re.finditer(r"\}([^<>{}]+)<", src):
        text = m.group(1).strip()
        if not text or not CJK.search(text):
            continue
        if any(noise in text for noise in _JSX_NOISE):
            continue
        found.add(text)
    return found


#: --- ui2 English 守卫（global29 分片D） ---
#: 唯一权威 ui2-clean/index.html 的 islands bundle 是 frontend/src 的
#: 生成物（重复面不扫）；宿主可读段（JarvisClean 地基起）+ 懒加载
#: 宿主设置 chunk（host-settings.js，手写宿主面非生成物，present-only
#: 在位才查）+ frontend/src 字面量/JSX 文本 + HTML 文本/属性，对照
#: locales/en.json 设门：静态串必须有词条，动态模板参数化
#: （${}→{{vN}}）后必须有词条。压缩包/依赖里的假字面量（代码残片）
#: 按 _CODEISH 排除并计数登记。
EN_JSON = "frontend/src/workbench/locales/en.json"
HOST_SETTINGS_JS = "ui2-clean/assets/host-settings.js"
_CODEISH = ("function", "=>", "const ", "return ", ".jsx(", "children:",
            "querySelector", "addEventListener")


def _scan_strings(src: str) -> set:
    """字符扫描提取字符串字面量（跳注释，模板串保留 ${} 原样）。"""
    out = set()
    i, n = 0, len(src)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if src.startswith("<!--", i):
            j = src.find("-->", i + 4)
            i = n if j < 0 else j + 3
            continue
        c = src[i]
        if c in "\"'`":
            j, buf = i + 1, []
            while j < n:
                ch = src[j]
                if ch == "\\":
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                if c == "`" and src.startswith("${", j):
                    depth, k = 1, j + 2
                    while k < n and depth:
                        if src[k] == "{":
                            depth += 1
                        elif src[k] == "}":
                            depth -= 1
                        k += 1
                    buf.append(src[j:k])
                    j = k
                    continue
                if ch == c or (c != "`" and ch == "\n"):
                    break
                buf.append(ch)
                j += 1
            text = "".join(buf).strip()
            if text and CJK.search(text):
                out.add(text)
            i = j + 1
            continue
        i += 1
    return out


def _parameterize(template: str) -> str:
    out, i, num = [], 0, 0
    while i < len(template):
        if template.startswith("${", i):
            depth, j = 1, i + 2
            while j < len(template) and depth:
                if template[j] == "{":
                    depth += 1
                elif template[j] == "}":
                    depth -= 1
                j += 1
            num += 1
            out.append("{{v%d}}" % num)
            i = j
        else:
            out.append(template[i])
            i += 1
    return "".join(out)


def check_ui2_english(base: Path) -> dict:
    en_path = base / EN_JSON
    if not en_path.is_file():
        raise SystemExit(f"i18n_coverage: en 词典缺席 {en_path}（必查）")
    en = json.loads(en_path.read_text(encoding="utf-8"))
    literals = set()
    host = (base / UI2_INDEX).read_text(encoding="utf-8")
    marker = host.find("JarvisClean 地基")
    host_src = host[marker:] if marker >= 0 else host
    literals |= _scan_strings(host_src)
    # 懒加载宿主设置 chunk：present-only（稀疏检出缺席不挡门），
    # 在位则其 CJK 字面量与宿主可读段同一 EN 门槛。
    host_settings = base / HOST_SETTINGS_JS
    if host_settings.is_file():
        literals |= _scan_strings(
            host_settings.read_text(encoding="utf-8"))
    fe_root = base / "frontend" / "src"
    for path in sorted(fe_root.rglob("*")):
        if path.suffix not in (".ts", ".tsx") or "locales" in path.parts:
            continue
        literals |= _scan_strings(path.read_text(encoding="utf-8"))
        if path.suffix == ".tsx":
            src = path.read_text(encoding="utf-8")
            for m in re.finditer(r">([^<>{}]+)[<{]|\}([^<>{}]+)<", src):
                text = " ".join((m.group(1) or m.group(2)).split())
                if (text and CJK.search(text)
                        and not any(x in text for x in _JSX_NOISE)):
                    literals.add(text)
    body = re.sub(r"<script.*?</script>", "", host, flags=re.S)
    body = re.sub(r"<style.*?</style>", "", body, flags=re.S)
    for m in re.finditer(r">([^<>]+)<", body):
        text = " ".join(m.group(1).split())
        if text and CJK.search(text):
            literals.add(text)
    for m in re.finditer(r'(?:title|placeholder|aria-label)="([^"]*)"', body):
        if CJK.search(m.group(1)):
            literals.add(m.group(1).strip())
    missing_static, missing_dynamic, codeish = [], [], 0
    for literal in sorted(literals):
        if literal in en:
            continue
        if any(x in literal for x in _CODEISH) or (
                "<" in literal and (";" in literal or "}" in literal)):
            codeish += 1
            continue
        if "${" in literal:
            parameterized = _parameterize(literal)
            # 静态部无中文（如 {{v1}} · {{v2}}）：值是数据/标签，
            # 在源头翻译，不设参数化词条（恒等模式会挡碎片组合）。
            if CJK.search(parameterized) and parameterized not in en:
                missing_dynamic.append(literal)
        else:
            missing_static.append(literal)
    return {
        "en_entries": len(en),
        "en_values_cjk": sum(1 for v in en.values() if CJK.search(v)),
        "ui2_literals": len(literals),
        "ui2_missing_static": missing_static,
        "ui2_missing_dynamic": missing_dynamic,
        "ui2_codeish_excluded": codeish,
        "ui2_pattern_entries": sum(1 for k in en if "{{" in k),
    }


def check(root: Path | None = None) -> dict:
    base = ROOT if root is None else Path(root)
    ui2_path = base / UI2_INDEX
    if not ui2_path.is_file():
        raise SystemExit(
            f"i18n_coverage: ui2 主面缺席 {ui2_path}（唯一权威必查）")
    report: dict = {
        "missing_static": {},
        "missing_dynamic": {},
        "unverified_dynamic": [],
        "checked_files": [],
        "surfaces": {"ui2": True, "legacy": False},
        # ui2 English 守卫：宿主可读段+host-settings chunk（present-only）
        # +frontend/src 对 en.json 设门。
        **check_ui2_english(base),
    }
    report["ui2_cjk_literals"] = report["ui2_literals"]
    i18n_js = base / "console" / "theme" / "jarvis-i18n.js"
    legacy_present = i18n_js.is_file() or any(
        (base / rel).is_file() for rel in CORE_FILES)
    if not legacy_present:
        return report  # 旧面整面缺席：present-only 跳过，不挡 ui2
    report["surfaces"]["legacy"] = True
    js = i18n_js.read_text(encoding="utf-8")
    dictionary = _parse_dict_block(js, "DICT")
    fragments = _parse_dict_block(js, "FRAGMENTS")
    patterns = _parse_patterns(js)
    covered = dictionary | fragments
    # 动态串不能只“在表里”：对应 PATTERNS 正则必须真实存在于 jarvis-i18n.js，
    # 否则覆盖检查是自欺欺人。用静态前缀（第一个 ${ 或 ( 之前）去模式源码里找。
    pattern_src = "\n".join(patterns)
    for literal in DYNAMIC_PATTERNS:
        static_prefix = re.split(r"\$\{|[（(]", literal, maxsplit=1)[0].strip(" ·：")
        if len(static_prefix) >= 2 and static_prefix not in pattern_src:
            report["unverified_dynamic"].append(literal)
    for rel in CORE_FILES:
        path = base / rel
        literals = extract_cjk_literals(path)
        report["checked_files"].append({"file": rel, "literals": len(literals)})
        for literal in sorted(literals):
            if literal in covered:
                continue
            if literal in DYNAMIC_PATTERNS or literal in EXCLUDED:
                continue
            if "${" in literal:
                report["missing_dynamic"].setdefault(rel, []).append(literal)
            else:
                report["missing_static"].setdefault(rel, []).append(literal)
    return report


def main(argv: list) -> int:
    report = check()
    missing_static = sum(len(v) for v in report["missing_static"].values())
    missing_dynamic = sum(len(v) for v in report["missing_dynamic"].values())
    unverified = report["unverified_dynamic"]
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"ui2 English 守卫：en 词条 {report['en_entries']}（参数化 "
              f"{report['ui2_pattern_entries']}，值含中文 {report['en_values_cjk']}）"
              f"· CJK 字面量 {report['ui2_literals']} · 静态缺失 "
              f"{len(report['ui2_missing_static'])} · 动态缺失 "
              f"{len(report['ui2_missing_dynamic'])} · 代码残片排除 "
              f"{report['ui2_codeish_excluded']}")
        for item in report["ui2_missing_static"]:
            print(f"  ui2 缺失静态串：{item!r}")
        for item in report["ui2_missing_dynamic"]:
            print(f"  ui2 缺失动态串：{item!r}")
        if not report["surfaces"]["legacy"]:
            print("[skip] 旧 console 面缺席（present-only，不挡 ui2）")
        print(f"DICT/FRAGMENTS 覆盖检查：核心文件 {len(report['checked_files'])} 个")
        for rel, items in report["missing_static"].items():
            print(f"  缺失静态串 {rel}（{len(items)}）：")
            for item in items:
                print(f"    - {item!r}")
        for rel, items in report["missing_dynamic"].items():
            print(f"  缺失动态串 {rel}（{len(items)}）：")
            for item in items:
                print(f"    - {item!r}")
        for item in unverified:
            print(f"  动态串无对应 PATTERNS 正则：{item!r}")
        print(f"静态缺失 {missing_static} · 动态缺失 {missing_dynamic} · "
              f"未验证动态 {len(unverified)}")
    ui2_ok = (not report["ui2_missing_static"]
              and not report["ui2_missing_dynamic"]
              and report["en_values_cjk"] == 0)
    return 0 if (ui2_ok and missing_static == 0 and missing_dynamic == 0
                 and not unverified) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
