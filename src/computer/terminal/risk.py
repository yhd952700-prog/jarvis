"""命令风险评估：Hermes approval/detection 纯算法 + permission_center 四档。

风险分级（fail-closed，只许升级不许降级）：
- hardline：检测硬线（删根/关机/写裸设备等），任何档位、任何批准都不执行。
- sensitive：sudo 提权、凭证/密钥访问、对外发送/发布类（git push、
  curl 上传、scp/rsync 远程写等）——敏感恒问，四档（ask_first/run_all/
  never_ask/purchase_always）全部先问，与 permission_center 敏感第六类
  + 保留边界恒问同口径，档位与逐项 auto 都不能放行。
- dangerous：检测危险模式（递归删除、curl|sh、chmod 777 等）。
- safe：未命中。

四档语义与 src/permission_center/service.py APPROVAL_TIERS 对齐：
ask_first 高风险先问；run_all 自动但不可逆（dangerous 视为不可逆类）
仍确认；purchase_always 仅购买/保留边界先问（dangerous 自动）；
never_ask 从不问（dangerous 自动）。sensitive/hardline 是四档共同底线。
Bot 终端另有逐命令审批的更严本地策略（见 service.py），四档在此只作
地板：never_ask 不豁免终端 flag + 逐命令审批。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.computer.terminal.detection.patterns import (
    _SCAN_INCOMPLETE_DESCRIPTION,
    detect_dangerous_command,
    detect_hardline_command,
    hardline_scan_incomplete,
)
from src.computer.terminal.detection.remote_vcs import detect_remote_writes

RISKS = ("safe", "dangerous", "sensitive", "hardline")
APPROVAL_TIERS = ("ask_first", "run_all", "never_ask", "purchase_always")

# Privilege escalation, incl. wrapper chains (env/command/xargs/timeout/
# nice/nohup/eval ...) and doas/pkexec: previously env sudo / pkexec read
# safe (risk-check-b). Wrapper args are flags, durations or assignments.
_SUDO_RE = re.compile(
    r"(?:^|[\n;&|]\s*)"
    r"(?:(?:\S+/)?(?:env|command|exec|xargs|timeout|nice|nohup|eval|"
    r"stdbuf|setsid)(?:\s+(?:-\S+|\d+(?:\.\d+)?[smhd]?|"
    r"[A-Za-z_]\w*=\S*))*\s+)*"
    r"(?:\S+/)?(?:sudo|doas|pkexec)(?:\s|$)", re.IGNORECASE)
_SUDO_STDIN_RE = re.compile(r"\bsudo\b[^;&|\n]*\s-\w*S\b|--stdin\b", re.IGNORECASE)
# 对外发送/发布与凭证面：命令形态的敏感第六类 + 保留边界。
_SENSITIVE_RES = (
    (re.compile(r"\bgit\b[^;&|\n]*\bpush\b", re.IGNORECASE),
     "git push (external publish)"),
    (re.compile(r"\b(?:curl|wget)\b[^;&|\n]*(?:\s-[a-zA-Z]*[dFT]\b|--data|--form|--upload-file|--json|--post-data|--post-file|--body-data|--body-file)",
                re.IGNORECASE),
     "upload via curl/wget (external send)"),
    (re.compile(r"\b(?:scp|rsync|sftp)\b[^;&|\n]*\s(?:\S+@)?[\w][\w.-]*:", re.IGNORECASE),
     "remote file transfer (external send)"),
    (re.compile(r"\b(?:gh|glab)\b[^;&|\n]*\b(?:release|pr\s+merge|api\b[^;&|\n]*-X\s*(?:POST|PUT|PATCH|DELETE))",
                re.IGNORECASE),
     "remote repository write (external publish)"),
    (re.compile(r"(?:~|\$home|\$\{home\})/\.(?:ssh|aws|gnupg)\b|"
                r"\bid_(?:rsa|ed25519|ecdsa|dsa)\b|"
                r"(?:^|[\s'\"=])\.env(?:\.[\w-]+)?(?:\s|$|['\"])",
                re.IGNORECASE),
     "credential/secret file access"),
    (re.compile(r"\b(?:passwd|useradd|usermod|userdel|groupadd|groupmod|groupdel|visudo)\b", re.IGNORECASE),
     "account/privilege administration"),
)
_SENSITIVE_WORDS = (
    "credential", "secret", "ssh", "upload", "exfiltrat", "password",
    "token", "private key", "sensitive",
)


@dataclass(frozen=True)
class CommandAssessment:
    risk: str
    description: str = ""
    pattern_key: str = ""
    scan_incomplete: bool = False

    def requires_approval(self, tier: str = "ask_first") -> bool:
        # A tampered safe+scan_incomplete row still asks (risk-check-b).
        if self.scan_incomplete is True:
            return True
        return tier_requires_approval(self.risk, tier)

    def as_dict(self) -> dict:
        # Judged presentation: container/secret-shaped fields never ride,
        # garbage risk reads unknown, false-string incomplete reads False.
        from src.common.terminal_value import risk_or_unknown

        def text(v: object) -> str:
            return v[:500] if type(v) is str else ""

        return {"risk": risk_or_unknown(self.risk),
                "description": text(self.description),
                "pattern_key": text(self.pattern_key),
                "scan_incomplete": self.scan_incomplete is True}


def tier_requires_approval(risk: str, tier: str = "ask_first") -> bool:
    """四档判定：sensitive/hardline 恒问（共同底线），其余按档位。

    Unknown/garbage risk asks (fail-closed): it previously read
    as no-approval-needed.
    """
    from src.common.terminal_value import risk_or_unknown, tier_or_default

    judged = risk_or_unknown(risk)
    if judged in ("sensitive", "hardline", "unknown"):
        return True
    if judged != "dangerous":
        return False
    tier = tier_or_default(tier)
    # run_all 仍确认不可逆类（permission_center delete/deploy 同口径）；
    # purchase_always/never_ask 对 dangerous 自动。
    return tier in ("ask_first", "run_all")


def assess_command(command: str) -> CommandAssessment:
    """纯算法评估一条命令（不执行、不读配置、不建审批）。"""
    from src.common.terminal_value import command_text_or_none

    judged = command_text_or_none(command)
    if judged is None:
        return CommandAssessment(
            "dangerous", "invalid command shape; human approval required",
            "invalid_shape", scan_incomplete=True)
    text = judged
    if not text.strip():
        return CommandAssessment("safe", "empty command")
    is_hardline, hardline_desc = detect_hardline_command(text)
    if is_hardline:
        return CommandAssessment("hardline", str(hardline_desc or "hardline"),
                                 str(hardline_desc or "hardline"))
    incomplete = bool(hardline_scan_incomplete(text))
    # sudo：提权面与审批恒问绑定（不启用 sudo 密码注入/askpass 面）；
    # sudo -S 从 stdin 读密码直接按敏感处理，绝不自动供密。
    if _SUDO_RE.search(text):
        desc = ("sudo reading password from stdin (sensitive)"
                if _SUDO_STDIN_RE.search(text)
                else "sudo privilege escalation (sensitive)")
        return CommandAssessment("sensitive", desc, "sudo",
                                 scan_incomplete=incomplete)
    for pattern, desc in _SENSITIVE_RES:
        if pattern.search(text):
            return CommandAssessment("sensitive", desc, desc,
                                     scan_incomplete=incomplete)
    # Hermes remote_vcs 精确面（orphan 复跑接线）：粗正则漏掉的远程写
    # （如 gh api -f 隐式 POST）在此升级 sensitive，只升不降；扫描预算
    # 耗尽的占位描述不冒充已见远程写，仍走下方 incomplete 分支。
    remote_writes = [d for d in detect_remote_writes(text)
                     if d != _SCAN_INCOMPLETE_DESCRIPTION]
    if remote_writes:
        desc = remote_writes[0]
        return CommandAssessment("sensitive", desc, desc,
                                 scan_incomplete=incomplete)
    is_dangerous, pattern_key, description = detect_dangerous_command(text)
    if is_dangerous:
        desc = str(description or pattern_key or "dangerous command")
        lowered = desc.lower()
        if any(word in lowered for word in _SENSITIVE_WORDS):
            return CommandAssessment("sensitive", desc, str(pattern_key or desc),
                                     scan_incomplete=incomplete)
        return CommandAssessment("dangerous", desc, str(pattern_key or desc),
                                 scan_incomplete=incomplete)
    if incomplete:
        # 扫描预算耗尽且硬线未命中：只能由人批准（Hermes gate 同口径）。
        return CommandAssessment(
            "dangerous", "command scan incomplete; human approval required",
            "scan_incomplete", scan_incomplete=True)
    return CommandAssessment("safe", "", "", scan_incomplete=False)
