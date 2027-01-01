"""单人 + Space 隔离验收（legacy12 重定向，Hughes 2026-12-15/21）。

旧 multiuser 验收按多账号树契约驱动注册/登录/成员激活；legacy12 已删
注册/登录/账号树路由（CI 50874806108：注册 405、登录 404、连锁 401），
脚本面未跟单人转向。本验收按现行契约重定向，**不删负测**：

1. 单人入口：无注册/无密码登录面（删除路由保持 404/405）、回环
   local-session 静默换主人令牌、非回环 Origin 403、无令牌 401；
2. Space 隔离：一公司一 Space，两 Space 记录互不可见（数据分离）、
   伪造/不存在 Space 一律中性 404、无令牌读记录 401、加不存在的
   成员被拒（不造假成员）；
3. 主人数据归属：记忆条目只归主人、导出面无令牌拒绝。

隔离实例 + 真实 HTTP（复用 account_tree_e2e 的 Instance 夹具，仅夹具，
不再驱动已删账号树）。退出码：0 全绿，1 有失败。
"""
from __future__ import annotations

import os
import secrets
import sys
from typing import Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from account_tree_e2e import (
    Instance, Report, configure_harness, request)

# configure_harness is re-exported for run_multiuser_acceptance.
__all__ = ["Instance", "Report", "configure_harness", "request"]

#: 验收分组（run_multiuser_acceptance 入口按此出表）。
REQUIREMENT_ITEMS: Dict[str, List[str]] = {
    "S1": ["单人入口"],
    "S2": ["Space隔离"],
    "S3": ["主人数据"],
}


def run() -> Report:
    report = Report()
    inst = Instance("jarvis-single-user-")
    nonce = "space-nonce-" + secrets.token_hex(6)
    try:
        # --- S1 单人入口：删除面保持删除，本机会话是唯一入口 ---
        status, _ = request(
            "POST", inst.base + "/v1/auth/login",
            {"principal": "owner", "secret": "not-a-real-password"},
        )
        report.check("单人入口", "无密码登录面（404）", status, 404)
        status, _ = request(
            "POST", inst.base + "/v1/accounts/register",
            {"principal": "someone", "password": "password-123456"},
        )
        report.check("单人入口", "无自助注册面（404/405）", status in (404, 405), True,
                     f"status={status}")
        status, _ = request(
            "POST", inst.base + "/v1/accounts/self-register",
            {"principal": "someone", "password": "password-123456"},
        )
        report.check("单人入口", "无自助开通面（404/405）", status in (404, 405), True,
                     f"status={status}")
        status, _ = request("GET", inst.base + "/v1/companies")
        report.check("单人入口", "无令牌访问受保护面被拒（401）", status, 401)
        status, _ = request(
            "POST", inst.base + "/v1/auth/local-session", {"client": "web"},
            headers={"Origin": "http://evil.example"},
        )
        report.check("单人入口", "非回环 Origin 换本机会话被拒（403）", status, 403)
        status, sess = request(
            "POST", inst.base + "/v1/auth/local-session", {"client": "web"},
            headers={"Origin": inst.base},
        )
        token = str(sess.get("access_token") or "")
        report.check(
            "单人入口", "回环 local-session 直达主人",
            (status, bool(token), sess.get("auth_method"), sess.get("principal")),
            (200, True, "local", "owner"),
        )
        status, me = request("GET", inst.base + "/v1/auth/me", token=token)
        report.check(
            "单人入口", "主人身份可读且为 owner",
            (status, me.get("principal"), me.get("is_owner")),
            (200, "owner", True),
        )

        # --- S2 Space 隔离负测 ---
        spaces: List[str] = []
        companies: List[str] = []
        for name in ("验收甲公司", "验收乙公司"):
            status, body = request(
                "POST", inst.base + "/v1/companies", {"name": name}, token=token)
            company = body.get("company") or {}
            report.check("Space隔离", f"建公司自动建 Space（{name}）",
                         (status, bool(company.get("space_id"))), (201, True))
            companies.append(str(company.get("company_id") or ""))
            spaces.append(str(company.get("space_id") or ""))
        report.check("Space隔离", "两公司 Space 互不相同",
                     len(set(spaces)), 2, f"spaces={spaces}")
        space_a, space_b = spaces
        status, _ = request(
            "POST", f"{inst.base}/v1/company-spaces/{space_a}/records",
            {"kind": "note", "payload": nonce}, token=token)
        report.check("Space隔离", "甲 Space 写记录", status, 201)
        status, listed_a = request(
            "GET", f"{inst.base}/v1/company-spaces/{space_a}/records", token=token)
        report.check(
            "Space隔离", "甲 Space 读回自己的记录",
            nonce in str(listed_a), True)
        status, listed_b = request(
            "GET", f"{inst.base}/v1/company-spaces/{space_b}/records", token=token)
        report.check(
            "Space隔离", "乙 Space 看不见甲的记录",
            (status, nonce in str(listed_b)), (200, False))
        fake = "sp-does-not-exist-" + secrets.token_hex(4)
        for label, method, path, payload in (
            ("伪造 Space 读记录中性 404", "GET",
             f"/v1/company-spaces/{fake}/records", None),
            ("伪造 Space 写记录中性 404", "POST",
             f"/v1/company-spaces/{fake}/records",
             {"kind": "note", "payload": nonce}),
            ("伪造 Space 读成员中性 404", "GET",
             f"/v1/company-spaces/{fake}/members", None),
            ("伪造公司中性 404", "GET", f"/v1/companies/co-{secrets.token_hex(4)}", None),
        ):
            status, _ = request(method, inst.base + path, payload, token=token)
            report.check("Space隔离", label, status, 404)
        status, _ = request(
            "GET", f"{inst.base}/v1/company-spaces/{space_a}/records")
        report.check("Space隔离", "无令牌读 Space 记录被拒（401）", status, 401)
        status, _ = request(
            "POST", f"{inst.base}/v1/company-spaces/{space_a}/members",
            {"principal_id": "no-such-person-" + secrets.token_hex(4),
             "role": "member"}, token=token)
        report.check("Space隔离", "加不存在的成员被拒（不造假成员）",
                     status in (400, 403, 404, 409, 422), True, f"status={status}")
        # 公司↔Space 配对：甲公司只指向甲 Space，不串乙。
        status, body = request(
            "GET", f"{inst.base}/v1/companies/{companies[0]}/space", token=token)
        report.check(
            "Space隔离", "公司与 Space 配对不串",
            (status, (body.get("space") or {}).get("space_id")),
            (200, space_a))

        # --- S3 主人数据归属 ---
        status, _ = request(
            "POST", inst.base + "/v1/memory/entries",
            {"text": "主人验收记忆 " + nonce, "source": "chat", "tags": []},
            token=token)
        report.check("主人数据", "主人写记忆", status in (200, 201), True,
                     f"status={status}")
        status, listed = request(
            "GET", inst.base + "/v1/memory/entries", token=token)
        report.check("主人数据", "主人读回自己的记忆",
                     nonce in str(listed), True)
        status, _ = request("GET", inst.base + "/v1/memory/entries")
        report.check("主人数据", "无令牌读记忆被拒（401）", status, 401)
        status, _ = request(
            "POST", inst.base + "/v1/owner/export/all",
            {"include_files": False})
        report.check("主人数据", "无令牌导出被拒（401）", status, 401)
    finally:
        inst.stop()
    return report


def main(argv: Optional[List[str]] = None) -> int:
    from src.common.stdio import ensure_utf8_streams

    ensure_utf8_streams()
    report = run()
    failed = report.failed()
    print(f"\n单人 + Space 隔离验收：{len(report.rows)} 项，失败 {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
