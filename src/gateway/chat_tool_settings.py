"""聊天工具（技能页 B 栏）开关的持久化存储与分档表。

技能页透明化（``plans/skill-transparency.md`` §4/§5.4/§7.2）的一半是
“每个聊天工具都能开能关”：本模块只管**开关落盘 + 分档**，HTTP 层在
``src/gateway/skills.py``，注册闸在 ``src/ai/tools/kernel_tools.py``，
执行闸在 ``src/ai/tool_registry.py``。

分档（四档权限 + 三档确认）：

* A 档：只读 / 纯计算。默认开，开关不问（``confirm="none"``）。
* B 档：写文件 / 联网 / 查知识库 / 跑命令。默认关，开关不问。
* C 档：操控电脑 / 看屏幕。默认关，开关要正式确认（``confirm="formal"``，
  须 ``confirm=true`` + ``acknowledge_risk`` 复述档位，否则 409）。
* 未知工具（表里没有的 id）：一律按 C 档处理——默认关、要正式确认，
  绝不默认当安全；前端显示“来源未知 / 权限未知”。

例外 —— ``jarvis.web.search``（联网检索，默认开）：

开关本体**不在**本文件，在 ``src/ai/web_research.py`` 的
``data/privacy_settings.json``（``web_research_enabled``），与设置页是
同一个开关，不许做两套。本模块只登记它的分档（B 档 / 联网 / 默认开，验收 D4），
``is_chat_tool_enabled`` / ``set_chat_tool_enabled`` 遇到它时转调
``web_research``（函数内懒导入，避免 gateway → ai 的模块级循环）。

存储约定与 ``SkillStore`` 一致：路径经 ``resolve_store_path`` 解析
（优先 ``JARVIS_WORKSPACE_ROOT``，其次 ``JARVIS_DATA_DIR``，最后仓库根），
写入先写同目录临时文件再 ``os.replace``。文件损坏 / 读不懂时按“没有改过”
处理（只用默认档），不编一个空开关表假装全关——B/C 档默认就是关的，
A 档默认开是写明的档位，不是猜的。
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from typing import Any, Dict, List, Optional

from src.common.data_paths import workspace_store_path
from src.common.settings_value import (
    judged_enabled, judged_grade, judged_overrides, judged_path,
    judged_settings_document, judged_tool_id)
from src._time import utc_now_iso_aware_seconds as _now

logger = logging.getLogger(__name__)

#: 开关文件的文件名（落在数据根 / 工作区根下）。
SETTINGS_FILENAME = "jarvis_chat_tool_settings.json"

#: 聊天工具 id（``Tool.tool_id``）→ 分档。``permissions`` 只取四档：
#: ``read`` 只读、``write`` 写文件/写数据、``network`` 联网、``exec`` 跑命令。
CHAT_TOOL_GRADES: Dict[str, Dict[str, Any]] = {
    # ---- A 档：只读 / 纯计算，默认开，开关不问 ----
    "jarvis.memory.search": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.audit.query": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.system.status": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.plugin.calculate": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.base64": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.hash": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.units": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.timezone": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    # A3r §7 能力自查打开的三个纯计算插件：无网络、无写文件，A 档默认开。
    "jarvis.plugin.uuid": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.roman_numeral": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.plugin.slug": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    # ---- B 档：写文件 / 联网 / 查知识库 / 跑命令，默认关，开关不问 ----
    "jarvis.knowledge.search": {
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.file.read": {
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.file.list": {
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.python.compute": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.personal.set_preference": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.personal.add_fact": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.personal.set_display_name": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.reminder.manage": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 机主纠错规矩（S3-2 纠错回路）：查询只读 A 档默认开；沉淀/撤销是
    # 写数据，B 档默认关，Owner 在技能页开启后进聊天工具集。
    "jarvis.correction_rules.list": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.correction_rules.manage": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # Bot/分组管理 + 立即备份（完善第二轮 D 精而简审计补的聊天通路）：
    # 写本账号数据，B 档默认关，Owner 在技能页开启后进聊天工具集。
    "jarvis.workbench.bots": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.backup.now": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 云备份快照（大升级第二季 V10）：口令加密、可带走的快照，恢复是
    # 高影响写操作——与 backup_now 同为 B 档默认关，工具内 restore/delete
    # 还要用户亲口确认（confirm=true）；口令不保存、不回显。
    "jarvis.backup.cloud": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 用量查询（大升级 U1）：纯只读、只看本人账本，A 档默认开——
    # 「这个月用了多少」是用户最自然的一句问话，不该还要先去技能页开开关。
    "jarvis.usage.report": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    # 版本更新（大升级 U2）：检查只读 A 档默认开；应用是高风险写操作，
    # B 档默认关，且工具内还要用户亲口确认（confirm=true）才执行。
    "jarvis.upgrade.check": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.upgrade.apply": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 主动管家（大升级 U4）：简报生成是只读汇总，A 档默认开；模板开关
    # 会落成真例程（写），B 档默认关，与 manage_bots 同一口径。
    "jarvis.briefing.now": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.routine.templates": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 主动管家补完（第二季 V2）：简报语音播报会起后台合成并出声（写），
    # B 档默认关；Web Push 含写与联网（订阅/发送），B 档默认关，且推送
    # 本体另有总开关（默认关）双重把关。
    "jarvis.briefing.broadcast": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.push.notifications": {
        "grade": "B",
        "permissions": ["write", "network"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 团队编排（第二季 V8）：一次触发多位成员 Bot 的模型调用（写 + 联网 +
    # 实际花费），B 档默认关；工具内另有两步口径——不带 confirm 只出计划
    # 预览，用户确认后才真跑。
    "jarvis.team.orchestrate": {
        "grade": "B",
        "permissions": ["write", "network"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 成本智能路由（第二季 V9）：账号级开关写入（改设置），B 档默认关；
    # 路由本体另有「未配映射不生效 + 价格护栏」双重把关。
    "jarvis.cost.routing": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 多端同步（大升级 U5）：含写与联网（登记对端/发起同步），B 档默认关；
    # 同步本体另有总开关（默认关）与配对令牌双重把关。
    "jarvis.sync.manage": {
        "grade": "B",
        "permissions": ["read", "write", "network"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 语音状态（大升级 U3）：纯只读状态查询，A 档默认开。
    "jarvis.voice.status": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    # 安卓 App 状态（大升级第二季 V3）：纯只读状态查询（读 manifest 与套件
    # 配置文件，不联网、不碰密钥），A 档默认开。
    "jarvis.twa.status": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    # 联网检索：分档登记在这里，开关本体在 web_research（见模块 docstring）。
    # 验收 D4：只读联网默认给模型（目录标可用、运行时没给等于功能不存在）；
    # Owner 显式关掉仍尊重。
    "jarvis.web.search": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    # 真浏览器（能力阶段，宪章决定 ④ 第二项）：读动作 B 档、默认开（验收 D4，
    # 只读浏览不提交；navigate 内有 SSRF 守卫，见 browser_tools）；
    # 只有提交表单是对外动作，C 档（开关要正式确认）+ 每次提交另须
    # 工作流审批单 approved（工具内实查 store，见 browser_tools.py）。
    "jarvis.browser.navigate": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.read": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.click": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.fill": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.evidence": {
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.wait": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.tabs": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.select": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": True,
    },
    "jarvis.browser.submit": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    # 语音（能力阶段，宪章决定 ④ 第三项）：转写只读本机音频、合成只写
    # 数据目录 wav，均 B 档默认关；引擎缺失时工具内诚实报错，不编结果。
    "jarvis.voice.transcribe": {
        "grade": "B",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    "jarvis.voice.speak": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    # X 实时（能力阶段，宪章决定 ④ 第六项）：未提供。Phase 4 stubs 线
    # 已撤下 jarvis.x.search_recent / jarvis.x.user_timeline 两项分档
    # （工具层回 not_available，见 x_tools.py）；待 Hughes 裁定开户/
    # 充值后由另线接线（注册 + 成本上限）再登记。
    # DeepSearch（能力阶段，宪章决定 ④ 第七项）：多轮只读研究，B 档默认关；
    # 走已合线的 web_search / 浏览器深读；X 实时未提供，不含 X 腿。
    "jarvis.research.deep": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    # 媒体（能力阶段，宪章决定 ④ 第四项）：出图提示词发往 Pollinations
    # （第三方免费免 Key）、视频是本机 ffmpeg 推镜，均 B 档默认关；云端
    # 文生视频未提供（Phase 4 stubs 线已删接口位置与价目表）。
    "jarvis.media.image": {
        "grade": "B",
        "permissions": ["network"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    "jarvis.media.video": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "plugin",
        "default_enabled": False,
    },
    "jarvis.tools.ocr": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.convert": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.download": {
        "grade": "B", "permissions": ["exec", "network"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.map": {
        "grade": "B", "permissions": ["network"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.tts_piper": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.chart": {
        "grade": "B", "permissions": [], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.caldav": {
        "grade": "B", "permissions": ["network"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.translate_argos": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.image_pillow": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.probe": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.docx": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.xlsx": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.sqlite": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.backup_zip": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.http_probe": {
        "grade": "B", "permissions": ["network"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.plugin.qrcode": {
        "grade": "B", "permissions": ["write"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    "jarvis.tools.notify": {
        "grade": "B", "permissions": ["exec"], "confirm": "none",
        "source_kind": "plugin", "default_enabled": False,
    },
    # 派给一队（7-3 Step 2）：触发队员模型调用与下游动作，B 档默认关，
    # Owner 在技能页开了才进聊天工具集。
    "jarvis.team.delegate": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 运行已安装技能（Q1 聊天接线）：触发技能脚本执行，B 档默认关，
    # Owner 在技能页开了才进聊天工具集。技能本身还要在技能中心启用，
    # 且首次运行须 Hughes 确认（SkillRuntime.run 的审批语义）。
    "jarvis.skill.run": {
        "grade": "B",
        "permissions": ["exec"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 技能包生态（大升级第二季 V7）：列表/预览是只读，A 档默认开；
    # 安装/升级/卸载是写操作，B 档默认关，Owner 在技能页开了才进聊天
    # 工具集，且工具内还有 confirm=true 二次校验（用户亲口确认才执行，
    # 与 apply_update 同口径）。
    "jarvis.skill.list_packages": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.skill.inspect_package": {
        "grade": "A",
        "permissions": ["read"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": True,
    },
    "jarvis.skill.install_package": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.skill.upgrade_package": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.skill.uninstall_package": {
        "grade": "B",
        "permissions": ["write"],
        "confirm": "none",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # ---- C 档：操控电脑 / 看屏幕，默认关，开关要正式确认 ----
    "jarvis.automation.session.open": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.session.close": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.session.status": {
        "grade": "C",
        "permissions": ["read"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.emergency_stop": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.observation.capture": {
        "grade": "C",
        "permissions": ["read"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.observation.disable": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.observation.enable": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    # 电脑操控（S3-4 EXEC 产品接线）：高危类别「电脑操控」--与 automation
    # 同属 C 档（操控电脑/看屏幕，默认关，开关要正式确认）；工具执行层
    # 另有白名单检查点（默认拒绝）+ 审批门（必批类动作走既有待批面）。
    "jarvis.desktop_control.status": {
        "grade": "C",
        "permissions": ["read"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.desktop_control.control": {
        "grade": "C",
        "permissions": ["exec"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
    "jarvis.automation.observation.status": {
        "grade": "C",
        "permissions": ["read"],
        "confirm": "formal",
        "source_kind": "builtin",
        "default_enabled": False,
    },
}

#: 未知工具的分档：C 档、权限未知、要正式确认、默认关。
UNKNOWN_GRADE: Dict[str, Any] = {
    "grade": "C",
    "permissions": [],
    "confirm": "formal",
    "source_kind": "unknown",
    "default_enabled": False,
}

#: 联网检索的工具 id——开关本体在 ``web_research``，不在本文件。
WEB_SEARCH_TOOL_ID = "jarvis.web.search"

_WRITE_LOCK = threading.RLock()


def settings_path() -> str:
    """开关文件的绝对路径（与 SkillStore 同一套解析规则）。"""
    return workspace_store_path(SETTINGS_FILENAME)


def grade_for(tool_id: str) -> Dict[str, Any]:
    """返回某工具的分档；表里没有的一律按未知（C 档）处理。"""
    entry = CHAT_TOOL_GRADES.get(judged_tool_id(tool_id))
    # settings-check-c: judged copy, caller cannot poison registry
    return judged_grade(entry if entry is not None else UNKNOWN_GRADE)


def _read_overrides(path: Optional[str] = None) -> Dict[str, bool]:
    """读取开关文件里的显式覆盖（tool_id → enabled）。

    文件缺失 / 损坏 / 不是对象时返回空 dict（只用默认档），并记一条警告；
    损坏的文件绝不静默改写——下一次显式开关时才会整体重写。
    """
    target = judged_path(path) if path is not None else settings_path()
    if target is None:
        raise ValueError("聊天工具开关路径无效。")
    try:
        if os.path.getsize(target) > 1_048_576:
            return {}
        with open(target, "r", encoding="utf-8") as handle:
            payload = judged_settings_document(handle.read(1_048_577))
    except FileNotFoundError:
        return {}
    except OSError as exc:
        logger.warning("chat tool settings unreadable (%s): %s",
                       target, type(exc).__name__)
        return {}
    overrides = payload.get("tools")
    if not isinstance(overrides, dict):
        return {}
    return judged_overrides(overrides, CHAT_TOOL_GRADES)


def _write_overrides(overrides: Dict[str, bool], path: Optional[str] = None) -> None:
    target = judged_path(path) if path is not None else settings_path()
    if target is None:
        raise ValueError("聊天工具开关路径无效。")
    directory = os.path.dirname(os.path.abspath(target))
    os.makedirs(directory, exist_ok=True)
    document = {"version": 1, "updated_at": _now(),
                "tools": judged_overrides(overrides, CHAT_TOOL_GRADES)}
    payload = json.dumps(document, ensure_ascii=False, indent=2)
    handle = None
    tmp_path = ""
    try:
        fd, tmp_path = tempfile.mkstemp(
            prefix=".chat-tools-", suffix=".tmp", dir=directory
        )
        handle = os.fdopen(fd, "w", encoding="utf-8")
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
        handle = None
        os.replace(tmp_path, target)
        tmp_path = ""
    except OSError as exc:
        raise OSError("聊天工具开关写入失败。本次修改没有落盘。") from exc
    finally:
        if handle is not None:
            try:
                handle.close()
            except OSError:  # pragma: no cover - 关闭失败无处可退
                pass
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:  # pragma: no cover - 临时文件残留无处可退
                pass


def is_chat_tool_enabled(tool_id: str, *, path: Optional[str] = None) -> bool:
    """某聊天工具当前是否启用（显式覆盖优先，其次分档默认）。

    ``jarvis.web.search`` 走 ``web_research.enabled()``（与设置页同一开关，
    环境变量可强制覆盖）；未知工具一律返回 False（默认关）。
    """
    tool_id = judged_tool_id(tool_id)
    if not tool_id:
        return False
    if tool_id == WEB_SEARCH_TOOL_ID:
        from src.ai import web_research

        return web_research.enabled() is True
    grade = grade_for(tool_id)
    overrides = _read_overrides(path)
    if tool_id in overrides:
        return overrides[tool_id]
    return bool(grade["default_enabled"])


def set_chat_tool_enabled(
    tool_id: str, enabled: bool, *, path: Optional[str] = None
) -> bool:
    """持久化某聊天工具的开关；返回改动前的有效值。

    未知工具拒绝写入（``ValueError``）——开关只能对登记在案的工具操作，
    前端/网关层对未知 id 应返回 404 而不是悄悄建一条。
    ``jarvis.web.search`` 转调 ``web_research.set_research_enabled``。
    """
    tool_id = judged_tool_id(tool_id)
    if tool_id not in CHAT_TOOL_GRADES:
        raise ValueError("未知聊天工具，没有可开关的登记。")
    judged = judged_enabled(enabled)
    if judged is None:
        raise ValueError("聊天工具开关须为布尔值。")
    previous = is_chat_tool_enabled(tool_id, path=path)
    if tool_id == WEB_SEARCH_TOOL_ID:
        from src.ai import web_research

        web_research.set_research_enabled(judged)
        return previous
    with _WRITE_LOCK:
        overrides = _read_overrides(path)
        overrides[tool_id] = judged
        _write_overrides(overrides, path)
    return previous


def effective_settings(path: Optional[str] = None) -> Dict[str, bool]:
    """全部登记工具的有效开关（显式覆盖 + 默认档），供列表端点与测试用。"""
    overrides = _read_overrides(path)
    result: Dict[str, bool] = {}
    for tool_id, grade in CHAT_TOOL_GRADES.items():
        if tool_id == WEB_SEARCH_TOOL_ID:
            from src.ai import web_research

            result[tool_id] = web_research.enabled() is True
        elif tool_id in overrides:
            result[tool_id] = overrides[tool_id]
        else:
            # settings-check-d: tampered "false" must not read True
            result[tool_id] = judged_grade(grade)["default_enabled"]
    return result


def known_tool_ids() -> List[str]:
    """已登记的聊天工具 id（分档表里的全部）。"""
    return [tid for tid in list(dict.keys(CHAT_TOOL_GRADES))
            if judged_tool_id(tid) == tid][:512]


__all__ = [
    "SETTINGS_FILENAME",
    "CHAT_TOOL_GRADES",
    "UNKNOWN_GRADE",
    "WEB_SEARCH_TOOL_ID",
    "settings_path",
    "grade_for",
    "is_chat_tool_enabled",
    "set_chat_tool_enabled",
    "effective_settings",
    "known_tool_ids",
]
