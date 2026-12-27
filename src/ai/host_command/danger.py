"""主机命令的两条判定：提权（一律拒绝）与危险（一次确认）。

**归属**：这是「命令字符串层」的判定，不是操作系统层的边界。它能拦住直白写法，
但拦不住刻意拼接/编码/由子进程自己生成的命令 —— 报告里必须如实这么写。

为什么不把危险命令直接拒掉：老板要的是「主机命令一并放开」，危险动作保留**一次
确认**（设置里可关，关闭本身进审计 G3）。而**提权**不在此列：全权模式也不提权，
始终以当前 Windows 用户身份运行（不碰 UAC / 服务 / 计划任务 / HKLM）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: 程序名出现在命令位置的形状：裸名、引号包住、路径前缀
#: （C:\\Windows\\System32\\runas.exe / .\\runas / /usr/bin/rm）、
#: 括号/调用符后都算命令位置——此前只认裸名，引号或全路径
#: 写法的提权/危险命令整类绕过判定（host-check-c）。
_PROG = r"(?:^|[\s;&|(\x22'])(?:[^\s;&|()\x22']*[\\/])?"

#: 提权特征：命中即 DENY，与模式无关（全权也不提权）。
_ESCALATION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("runas", re.compile(r"(?i)" + _PROG + r"runas(\.exe)?(\s|[\x22']|$)")),
    ("start-process-runas", re.compile(
        r"(?i)start-process[^\r\n]*?-verb\s*[:=]?\s*[\x22']?runas\b")),
    ("sc-service-change", re.compile(
        r"(?i)" + _PROG + r"sc(\.exe)?[\x22']?\s+(create|config|delete)\b")),
    ("new-service", re.compile(r"(?i)\bnew-service\b")),
    ("set-service", re.compile(r"(?i)\bset-service\b")),
    ("reg-hklm", re.compile(
        r"(?i)" + _PROG + r"reg(\.exe)?[\x22']?\s+(add|delete|import)\b[^\r\n]*hklm")),
    ("register-scheduled-task", re.compile(r"(?i)\bregister-scheduledtask\b")),
    ("schtasks-create", re.compile(
        r"(?i)" + _PROG + r"schtasks(\.exe)?[\x22']?\s+/create\b")),
    # danger-check 2026-12-27: plain-spelling escalation bypasses
    ("sudo", re.compile(r"(?i)" + _PROG + r"(sudo|gsudo)(\.exe)?(\s|[\x22']|$)")),
    ("psexec-system", re.compile(
        r"(?i)" + _PROG + r"psexec(\.exe)?[\x22']?\b[^\r\n]*\s-s\b")),
    ("net-account-change", re.compile(
        r"(?i)" + _PROG + r"net(\.exe)?[\x22']?\s+(user|localgroup)\b"
        r"[^\r\n]*\s/(add|delete)\b")),
    ("registry-hklm-property", re.compile(
        r"(?i)\b(set|new|remove)-itemproperty\b[^\r\n]*"
        r"(hklm:|hkey_local_machine)")),
)

#: 危险特征：全权模式下走「一次确认」（设置可关，关闭进审计）。
_DANGER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    # danger-check 2026-12-27: .exe spelling and flag-first order
    # (format /Q C:) previously read as ordinary; --help stays ordinary
    # because a drive letter must still appear.
    ("format", re.compile(
        r"(?i)" + _PROG + r"format(\.exe|\.com)?[\x22']?\b"
        r"(?:\s+/[a-z]+(?::[^\s]+)?)*\s+[a-z]:")),
    ("diskpart", re.compile(r"(?i)\bdiskpart(\.exe)?\b")),
    ("bcdedit", re.compile(r"(?i)\bbcdedit(\.exe)?\b")),
    ("disk-cmdlet", re.compile(
        r"(?i)\b(format-volume|clear-disk|remove-partition"
        r"|initialize-disk)\b")),
    ("del-recursive", re.compile(
        r"(?i)" + _PROG + r"(del|erase)(\.exe)?[\x22']?\b"
        r"[^\r\n]*(\s/s\b|\s/f\b|\s/q\b)")),
    ("remove-item-alias-recursive", re.compile(
        r"(?i)" + _PROG + r"ri\b[^\r\n]*-(recurse|force|rec|fo|r)\b")),
    ("rmdir-recursive", re.compile(
        r"(?i)" + _PROG + r"(rmdir|rd)(\.exe)?[\x22']?\b[^\r\n]*\s/s\b")),
    (
        "remove-item-recursive",
        re.compile(
            r"(?i)\bremove-item\b[^\r\n]*"
            r"-(recurse|force|rec|fo|r)\b"),
    ),
    ("rm-recursive-force", re.compile(
        r"(?i)" + _PROG + r"rm\s+(?:"
        r"-[a-z]*r[a-z]*f[a-z]*|-[a-z]*f[a-z]*r[a-z]*"
        r"|-[a-z]*r[a-z]*\s+-[a-z]*f[a-z]*"
        r"|-[a-z]*f[a-z]*\s+-[a-z]*r[a-z]*"
        r"|--recursive\b[^\r\n]*--force\b"
        r"|--force\b[^\r\n]*--recursive\b"
        # mixed long/short spellings (rm -r --force) read ordinary before
        r"|-[a-z]*r[a-z]*\s+--force\b"
        r"|-[a-z]*f[a-z]*\s+--recursive\b"
        r"|--recursive\b\s+-[a-z]*f[a-z]*"
        r"|--force\b\s+-[a-z]*r[a-z]*)")),
    ("shutdown", re.compile(
        r"(?i)" + _PROG + r"shutdown(\.exe)?[\x22']?\s+(/s|/r|/p|/g|-s|-r)\b")),
    ("restart-computer", re.compile(r"(?i)\brestart-computer\b")),
    ("stop-computer", re.compile(r"(?i)\bstop-computer\b")),
    # danger-check 2026-12-27: shadow/backup deletion, wipe, log
    # clearing, ownership/ACL seizure, critical-process kill
    ("vssadmin-delete", re.compile(
        r"(?i)" + _PROG + r"vssadmin(\.exe)?[\x22']?\s+delete\b")),
    ("wbadmin-delete", re.compile(
        r"(?i)" + _PROG + r"wbadmin(\.exe)?[\x22']?\s+delete\b")),
    ("cipher-wipe", re.compile(
        r"(?i)" + _PROG + r"cipher(\.exe)?[\x22']?\s+/w\b")),
    ("wevtutil-clear", re.compile(
        r"(?i)" + _PROG + r"wevtutil(\.exe)?[\x22']?\s+(cl|clear-log)\b")),
    ("clear-eventlog", re.compile(r"(?i)\bclear-eventlog\b")),
    ("takeown", re.compile(r"(?i)" + _PROG + r"takeown(\.exe)?\b")),
    ("icacls-grant", re.compile(
        r"(?i)" + _PROG + r"icacls(\.exe)?[\x22']?\b[^\r\n]*\s/grant\b")),
    ("taskkill-critical", re.compile(
        r"(?i)" + _PROG + r"taskkill(\.exe)?[\x22']?\b[^\r\n]*"
        r"\b(lsass|csrss|winlogon|smss|services|wininit)\.exe\b")),
)


@dataclass(frozen=True)
class DangerReport:
    """一条命令的判定结果；两项都为空即普通命令。"""

    escalation: str | None = None
    dangerous: str | None = None

    @property
    def is_escalation(self) -> bool:
        return bool(self.escalation)

    @property
    def is_dangerous(self) -> bool:
        return bool(self.dangerous)

    def describe(self) -> dict[str, str | None]:
        return {"escalation": self.escalation, "dangerous": self.dangerous}


def classify(command: str) -> DangerReport:
    """按命令字符串判定。空命令按普通命令处理（由调用方拒绝空命令）。

    非字符串命令读作提权级拒绝（invalid-command）：形状垃圾绝不
    按普通命令放行，也不崩分类器（shell-check 2026-12-26）。
    """
    if command is not None and not isinstance(command, str):
        return DangerReport(escalation="invalid-command")
    text = command or ""
    escalation = next(
        (name for name, pattern in _ESCALATION_PATTERNS if pattern.search(text)), None
    )
    dangerous = next(
        (name for name, pattern in _DANGER_PATTERNS if pattern.search(text)), None
    )
    return DangerReport(escalation=escalation, dangerous=dangerous)


def escalation_names() -> list[str]:
    return [name for name, _ in _ESCALATION_PATTERNS]


def danger_names() -> list[str]:
    return [name for name, _ in _DANGER_PATTERNS]
