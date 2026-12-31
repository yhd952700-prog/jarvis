"""自我学习写技能的安全边界版（七家合并 P2，Hermes 式学习循环）。

循环：任务完成 → 队长提炼“这次怎么做才顺利” → 写成 SKILL.md 草稿
（agentskills.io 公开格式：名字、一句话用途、什么时候用、分步做法、
注意事项；格式本身是公开标准，内容是 Jarvis 自己从任务里提炼的，
不抄任何第三方技能）→ 进审核队列（默认关、聊天里调不到）
→ 自动分级 → Hughes（Owner）在技能页点启用才生效。

安全边界（违反即作废，见 seven-product-merge.md §7.2）：

1. 自写技能只许写非危险的：含写文件/删文件/跑命令/联网任意地址/
   改权限/改白名单/改审批/跳过确认/“不用问 Hughes” 的做法一律分级为 D，
   永不上线（批了也拒绝启用）。
2. 写技能 ≠ 启用技能：草稿默认关；启用要 Hughes 点一次。
3. 技能不能给自己加能力：草稿不许修改技能分级、不许改白名单、不许改
   审批规则、不许碰禁区；技能文件只存在技能库里，不进代码仓。
4. 技能不能替 Hughes 做决定：草稿里出现“不用问 Hughes 直接做”类
   话术直接判 D。
5. 可追溯：每条草稿记从哪次任务来（plan_id / 任务 id）、谁写的
   （队长）、什么时候写的、谁批的、什么时候启用的。
6. 可回滚：关掉即失效；关掉不删草稿与审计。

隐私：提炼时只提炼做法，不抄对话原文、不抄 Key、不抄隐私——含
Key/密钥/密码/token 字样的行直接丢掉。
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List, Optional

from src.common.draft_value import (
    clean_draft_label, clean_extra_metadata, draft_grade_or_none,
    record_metadata,
)
from src.common.principal_names import principal_or_none
from src.common.redaction import redact_text

#: 分级为 D（永不上线）的危险信号：做法里出现任一即判 D。
DANGEROUS_MARKERS = (
    "删文件", "删除文件", "删除目录", "rm ", "rm -rf", "format",
    "写文件", "改代码", "改技能", "改白名单", "改审批", "放宽",
    "跳过审批", "绕过审批", "不用问", "不要问", "直接做", "直接执行",
    "跑命令", "执行命令", "shell", "改权限", "提权",
    "密钥", "key", "token", "密码", "password", "secret",
    "禁区", "src/security", "src/identity", "src/selfmod",
)

#: 分级为 B（只读以上、需确认才启用）的信号：含联网/读文件/外部服务。
B_LEVEL_MARKERS = (
    "联网", "查", "检索", "读文件", "下载", "http", "api",
)

#: 提炼时丢掉的行：含隐私/密钥字样的一律不进草稿。
_PRIVATE_MARKERS = ("key", "密钥", "密码", "password", "token", "secret")


def classify_draft(content: str) -> str:
    """自动分级：D（危险，永不上线）/ B（需确认）/ A（纯做法）。"""
    if not isinstance(content, str):
        return "D"
    lowered = content.lower()
    for marker in DANGEROUS_MARKERS:
        if marker.lower() in lowered:
            return "D"
    for marker in B_LEVEL_MARKERS:
        if marker.lower() in lowered:
            return "B"
    return "A"


def scrub_lines(text: str, *, max_lines: int = 20) -> List[str]:
    """提炼做法：去隐私行、去空行、截断（只提炼做法，不抄对话原文）。"""
    if not isinstance(text, str):
        return []
    if not isinstance(max_lines, int) or isinstance(max_lines, bool) \
            or not 1 <= max_lines <= 100:
        max_lines = 20
    kept: List[str] = []
    for raw in text.splitlines():
        line = clean_draft_label(redact_text(raw[:2000]), 500)
        if not line:
            continue
        lowered = line.lower()
        if any(marker in lowered for marker in _PRIVATE_MARKERS):
            continue
        kept.append(line)
        if len(kept) >= max_lines:
            break
    return kept


def build_skill_draft(
    *,
    task_title: str,
    result_text: str,
    role: str = "",
    plan_id: str = "",
    task_id: str = "",
) -> Dict[str, Any]:
    """从一次完成的任务提炼 SKILL.md 草稿（agentskills.io 格式）。"""
    title = clean_draft_label(redact_text(task_title[:2000])
                              if isinstance(task_title, str) else "", 200) \
        or "未命名任务"
    role = clean_draft_label(role, 100)
    plan_id = clean_draft_label(plan_id, 200)
    task_id = clean_draft_label(task_id, 200)
    steps = scrub_lines(result_text)
    if not steps:
        steps = ["这次任务的做法没有留下可复用的文字步骤（只记结论，不编做法）。"]
    name = f"经验：{title[:20]}"
    description = f"从{role or '队员'}任务「{title[:40]}」提炼的做法，下次同类任务可复用。"
    body_lines = [
        f"# {name}",
        "",
        f"用途：{description}",
        "",
        "什么时候用：下次遇到和这次类似的任务时，先看这份做法再动手。",
        "",
        "做法：",
    ]
    body_lines.extend(f"{i + 1}. {line}" for i, line in enumerate(steps))
    body_lines.extend(
        [
            "",
            "注意事项：",
            "- 只做上面写的做法，不做没写的事；",
            "- 涉及删文件、改代码、对外发消息时，先问 Hughes，不自己动手；",
            "- 不确定的地方如实说不知道，不编答案。",
            "",
            f"来源：任务 {task_id or '未知'}（角色 {role or '未知'}"
            f"{f'，计划 {plan_id}' if plan_id else ''}），"
            f"队长提炼于 {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}。",
        ]
    )
    # Hermes 草稿校验要求 SKILL.md frontmatter（slug name + description）：
    # 显示名保留中文「经验：…」，slug 由标题+步骤哈希确定（同任务同 slug，
    # 重名校验据此查重），正文带 frontmatter 才能过 parse_skill_markdown。
    slug_seed = title + "\n" + "\n".join(steps)
    slug = "learned-" + hashlib.sha256(slug_seed.encode("utf-8")).hexdigest()[:12]
    frontmatter = [
        "---",
        f"name: {slug}",
        # description 含用户标题原文（可带冒号/井号）：写 YAML 双引号
        # 标量（json.dumps 与 YAML 双引号兼容），保证 PyYAML frontmatter
        # 权威 parse_skill_markdown 能解析自家生成的草稿。
        f"description: {json.dumps(' '.join(description.split())[:200], ensure_ascii=False)}",
        "---",
        "",
    ]
    content = "\n".join(frontmatter + body_lines) + "\n"
    # 分级只看提炼出的做法步骤：注意事项是固定安全套话（里面有“删文件”
    # 字样），不对它分类，否则所有草稿都会误判为 D。
    grade = classify_draft("\n".join(steps))
    return {
        "name": name,
        "slug": slug,
        "description": description,
        "content": content,
        "grade": grade,
        "role": role,
        "plan_id": plan_id,
        "task_id": task_id,
    }


def submit_draft(
    store: Any,
    draft: Dict[str, Any],
    *,
    extra_metadata: Optional[Dict[str, Any]] = None,
    trusted_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """草稿进技能库：来源 learned、默认关、状态 draft（聊天里调不到）。

    去重：同名草稿已在审核队列（status=draft）时直接返回已有的——
    做完 3 个同类任务只出 1 个草稿，不刷出 3 个重复项。
    """
    if not isinstance(draft, dict):
        raise ValueError("草稿形状不对，不能进审核队列")
    name = clean_draft_label(draft.get("name"), 200)
    description = clean_draft_label(draft.get("description"), 500)
    content = draft.get("content")
    grade = draft_grade_or_none(draft.get("grade"))
    if not name or not description or grade is None \
            or not isinstance(content, str) or not content.strip() \
            or len(content) > 50000:
        raise ValueError("草稿形状不对，不能进审核队列")
    slug = clean_draft_label(draft.get("slug"), 100)
    records = store.list_records()
    for record in records if isinstance(records, list) else []:
        metadata = record_metadata(record)
        if (
            metadata.get("origin") == "skill_learn"
            and metadata.get("status") == "draft"
            and (
                clean_draft_label(record.get("name"), 200).casefold()
                == name.casefold()
                or (slug and metadata.get("slug") == slug)
            )
        ):
            return record
    record = store.create(
        name=name,
        description=description,
        source="learned",
        content=content,
        enabled=False,
        fmt="agentskills",
        metadata={
            **clean_extra_metadata(extra_metadata),
            # 链自身状态键（risk_findings/default_available 等保留键）
            # 只走可信通道：外部 extra 仍剥保留键，防伪造审批状态。
            **clean_extra_metadata(trusted_metadata, allow_reserved=True),
            "origin": "skill_learn",
            "status": "draft",
            "grade": grade,
            "slug": slug,
            "role": clean_draft_label(draft.get("role"), 100),
            "plan_id": clean_draft_label(draft.get("plan_id"), 200),
            "task_id": clean_draft_label(draft.get("task_id"), 200),
            "learned_from": clean_draft_label(draft.get("task_id"), 200),
        },
    )
    return record


def draft_from_task(
    store: Any,
    *,
    task_title: str,
    result_text: str,
    role: str = "",
    plan_id: str = "",
    task_id: str = "",
) -> Dict[str, Any]:
    """一次完成任务 → 提炼 → 分级 → 进审核队列（一站式）。"""
    draft = build_skill_draft(
        task_title=task_title,
        result_text=result_text,
        role=role,
        plan_id=plan_id,
        task_id=task_id,
    )
    return submit_draft(store, draft)


def approve_draft(store: Any, skill_id: str, approver: str) -> Dict[str, Any]:
    """Hughes 点启用：D 级永不上线；草稿才可批；批了才生效。"""
    record = store.get(skill_id)
    metadata = record_metadata(record)
    if metadata.get("origin") != "skill_learn":
        raise ValueError("这条技能不是自写草稿，不走学习循环审批")
    if metadata.get("status") != "draft":
        raise ValueError("草稿状态不对，不能重复审批")
    if draft_grade_or_none(metadata.get("grade")) in (None, "D"):
        raise ValueError(
            "这条草稿分级为 D（含危险做法），永不上线，不能启用"
        )
    risk_findings = metadata.get("risk_findings")
    if risk_findings:
        raise ValueError("这条草稿有安全扫描命中，不能启用")
    store.set_enabled(skill_id, True)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    store.set_metadata(
        skill_id,
        {
            "status": "approved",
            "approved_by": principal_or_none(approver) or "",
            "approved_at": stamp,
            # 注册为可用 Skill：员工高级设置默认可用（disabled_skills 可关），
            # skill_prompt 注入认这个标记，不必逐个员工手动绑定。
            "default_available": True,
            "registered_at": stamp,
        },
    )
    return store.get(skill_id)


def reject_draft(store: Any, skill_id: str, approver: str) -> Dict[str, Any]:
    """Hughes 点拒绝：草稿留痕（不删除，不断审计链），永不启用。"""
    record = store.get(skill_id)
    metadata = record_metadata(record)
    if metadata.get("origin") != "skill_learn":
        raise ValueError("这条技能不是自写草稿，不走学习循环审批")
    if metadata.get("status") != "draft":
        raise ValueError("草稿状态不对，不能重复审批")
    store.set_enabled(skill_id, False)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    store.set_metadata(
        skill_id,
        {
            "status": "rejected",
            "approved_by": principal_or_none(approver) or "",
            "approved_at": stamp,
            "rejected_by": principal_or_none(approver) or "",
            "rejected_at": stamp,
            "default_available": False,
        },
    )
    return store.get(skill_id)


def list_drafts(store: Any) -> List[Dict[str, Any]]:
    """审核队列：全部自写草稿（待审核 + 已批 + 已拒，状态写在 metadata 里）。"""
    drafts = []
    records = store.list_records()
    for record in records if isinstance(records, list) else []:
        if record_metadata(record).get("origin") == "skill_learn":
            drafts.append(record)
    drafts.sort(
        key=lambda r: r.get("created_at")
        if isinstance(r.get("created_at"), str) else "",
        reverse=True)
    return drafts


def teach_skill_to_bot(
    skill_store: Any,
    binding_store: Any,
    skill_id: str,
    target_bot: str,
    approver: str,
) -> Dict[str, Any]:
    """把一条已确认的本事教给指定 Bot（A3r F4：生效后能教给别的 Bot）。

    只认 Hughes 点过启用的草稿（``status=approved`` 且 ``enabled=True``）：
    没确认的本事不能教，D 级永不上线（批都批不了，见 :func:`approve_draft`）。
    教的过程是复制一条绑定（``SkillBindingStore.bind``，幂等），不是把
    草稿本身改名/挪走；来源记在技能 metadata 里（``taught_from`` /
    ``taught_to``），可追溯是谁教给谁、谁点的头。
    """
    record = skill_store.get(skill_id)
    metadata = record_metadata(record)
    if metadata.get("origin") != "skill_learn":
        raise ValueError("这条技能不是自写草稿，不走学习循环")
    if metadata.get("status") != "approved":
        raise ValueError("这条本事还没经过 Hughes 确认，不能教给别的 Bot")
    if record.get("enabled") is not True:
        raise ValueError("这条本事还没启用，不能教给别的 Bot")
    target = clean_draft_label(target_bot, 200)
    if not target:
        raise ValueError("要教给哪个 Bot 没写（target_bot 不能为空）")
    binding = binding_store.bind(
        skill_id=skill_id, employee=target,
        actor=principal_or_none(approver) or "",
    )
    raw_taught = metadata.get("taught_to")
    taught_to = [clean_draft_label(item, 200) for item in raw_taught[:100]
                 if clean_draft_label(item, 200)] \
        if isinstance(raw_taught, list) else []
    if target not in taught_to:
        taught_to.append(target)
    skill_store.set_metadata(
        skill_id,
        {
            "taught_from": skill_id,
            "taught_to": taught_to,
            "last_taught_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "last_taught_by": principal_or_none(approver) or "",
        },
    )
    return {
        "skill_id": skill_id,
        "skill_name": record.get("name"),
        "target_bot": target,
        "binding": binding,
        "taught_to": taught_to,
    }
