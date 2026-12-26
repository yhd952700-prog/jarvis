"""文件访问权限的统一入口（Windows ACL / POSIX 0600）。

为什么需要这个模块
------------------
Windows 的 ``os.chmod(mode)`` 只能切换只读位，**不构成访问控制**：文件实际
继承的是父目录 DACL。``%TEMP%`` 之类的目录默认带 ``BUILTIN\\Users:RX``，
把主密钥、审计链密钥写在里面且只做 ``chmod(0o600)``，等于把密钥暴露给本机
所有用户。

本模块是唯一入口：

* ``restrict_to_current_user``：去掉继承、只授予当前用户，并**读回复核**；
* ``is_restricted_to_current_user``：只读检查，用于决定是否需要收紧；
* ``ensure_restricted_to_current_user``：读取路径上的自愈——已受保护时零成本
  返回，未受保护才收紧。老装机用户的历史文件因此在下次启动时自动修复。

Windows 侧必须用 ``SetNamedSecurityInfo`` 而不是 ``SetFileSecurity``：
实测后者即使传入 ``PROTECTED_DACL_SECURITY_INFORMATION``，读回的
``SE_DACL_PROTECTED`` 仍未置位（control=``0x8004``），只是把显式 ACE 写了
进去；一旦父目录 ACL 再次传播，继承条目仍会回来。只有前者能同时做到
「替换 DACL」+「保护 DACL」。

POSIX 平台退回 ``0600`` 并复核 mode 位。

mode/DACL 判定唯一权威是 TS 核心
``sidecar/src/acl-judgement.ts``（双引擎 320 批 A，IPC
``security.acl``，Python 适配
src/dual_engine/acl_judgement.py，见 windows_acl）；本模块只探针与执行，
路径/SID 原文不进 IPC，核心不可用按未受限 fail-closed。
"""
from __future__ import annotations

import logging
import os
import stat
from pathlib import Path

from .windows_acl import _dacl_facts, _judge, _mode_restricted

logger = logging.getLogger("jarvis.common.fs_permissions")


def chmod_owner_only(path) -> None:
    """best-effort ``chmod 0o600``（fail-open）。

    与 restrict_to_current_user 的区别：不做 Windows ACL 收紧与读回复核，
    只给已在数据目录内的秘密文件加 POSIX owner-only 位；Windows 上
    0600 没有同等语义，失败不阻断。此前 gateway.totp 与
    voice.voiceprint 各写一份。
    """
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def restrict_to_current_user(path: Path) -> bool:
    """把文件/目录收紧为「仅当前用户可访问」，返回实际 ACL 的复核结果。"""
    target = Path(path)
    if os.name != "nt":
        try:
            os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            logger.warning("收紧文件权限失败：%s", target, exc_info=True)
            return False
        return _mode_restricted(target)
    try:
        import ntsecuritycon
        import win32api
        import win32security

        token = win32security.OpenProcessToken(
            win32api.GetCurrentProcess(), win32security.TOKEN_ALL_ACCESS
        )
        try:
            sid = win32security.GetTokenInformation(
                token, win32security.TokenUser
            )[0]
        finally:
            token.Close()
        dacl = win32security.ACL()
        dacl.AddAccessAllowedAce(
            win32security.ACL_REVISION, ntsecuritycon.FILE_ALL_ACCESS, sid
        )
        win32security.SetNamedSecurityInfo(
            str(target),
            win32security.SE_FILE_OBJECT,
            win32security.DACL_SECURITY_INFORMATION
            | win32security.PROTECTED_DACL_SECURITY_INFORMATION,
            None,
            None,
            dacl,
            None,
        )
    except Exception:  # noqa: BLE001 - ACL 失败必须按失败处理
        logger.warning("收紧文件 ACL 失败：%s", target, exc_info=True)
        return False
    return is_restricted_to_current_user(target)


def is_restricted_to_current_user(path: Path) -> bool:
    """只读检查：DACL 已保护、且只剩当前用户一条允许 ACE。"""
    target = Path(path)
    if os.name != "nt":
        return _mode_restricted(target)
    try:
        import win32security

        descriptor = win32security.GetFileSecurity(
            str(target), win32security.DACL_SECURITY_INFORMATION
        )
        control = descriptor.GetSecurityDescriptorControl()[0]
        facts = _dacl_facts(descriptor.GetSecurityDescriptorDacl())
        facts["protected"] = bool(
            control & win32security.SE_DACL_PROTECTED)
        return _judge("fs_dacl_gate", facts)
    except Exception:  # noqa: BLE001 - 读不到就按“未收紧”处理
        return False


def ensure_restricted_to_current_user(path: Path) -> bool:
    """读取路径上的自愈：未受保护就收紧，已受保护则不产生额外写入。

    返回最终是否处于「仅当前用户」状态。文件不存在时返回 ``False``（不创建）。
    收紧失败只记录告警，由调用方决定是否继续——密钥已经落盘，读不到才是更大
    的故障。
    """
    target = Path(path)
    try:
        if not target.exists():
            return False
        if is_restricted_to_current_user(target):
            return True
    except OSError:
        return False
    tightened = restrict_to_current_user(target)
    if tightened:
        logger.info("已自动收紧文件权限为仅当前用户：%s", target)
    else:
        logger.warning("文件权限仍非仅当前用户（收紧失败）：%s", target)
    return tightened
