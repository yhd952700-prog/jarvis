"""贾维斯（Jarvis）Windows 桌面集成层。

本包只做**系统层**支撑，不承载业务逻辑，也不导入或修改
``src/gateway``、``src/knowledge``、``src/automation``、``src/intel``、
``console-src`` 与 ``installer`` 的实现。

模块职责：
  * ``tray``        — pywin32 系统托盘；Win32 消息循环跑在独立线程。
  * ``service``     — 网关子进程的启动 / 停止；托盘与主服务的唯一边界。
  * ``app``         — 状态窗口 + 托盘 + 主服务装配；关闭窗口 = 最小化到托盘。
  * ``autostart``   — ``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``
                      自启登记（默认关闭，绝不写 HKLM）。
  * ``desktop_shortcut`` — 首次启动成功后在桌面建「贾维斯」快捷方式
                      （小铁图标，只建一次，启动失败不建）。
  * ``firewall``    — 只读检测 + 用户自助指引；**绝不**修改防火墙或安全软件。
  * ``diagnostics`` — 一键诊断 zip；白名单生成 + 强制脱敏。
  * ``about``       — 版本 / 构建时间 / 数据目录读取入口（供关于页使用）。
"""

from __future__ import annotations

import os
from pathlib import Path

#: 仓库根目录（``src/desktop`` 的上两级）。
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
LOG_DIR = REPO_ROOT / "logs"
#: 唯一前端权威（仓库根 ``ui2-workbench/``，与网关同源挂载同一真相；
#: 旧 console 树已于 2026-12-24 删除）。
CONSOLE_DIST = REPO_ROOT / "ui2-workbench"


#: 诊断包与桌面日志的默认落点（可用 ``JARVIS_DIAGNOSTICS_DIR`` 覆盖）。
def diagnostics_dir() -> Path:
    """诊断包默认输出目录：``%LOCALAPPDATA%\\Jarvis\\diagnostics``。"""
    # desktop-check-b: env dirs judged (bounded absolute, no
    # control chars); garbage falls through to the default.
    from src.common.desktop_value import judged_env_dir

    override = judged_env_dir(os.environ.get("JARVIS_DIAGNOSTICS_DIR"))
    if override is not None:
        return override
    local = judged_env_dir(os.environ.get("LOCALAPPDATA"))
    if os.name == "nt" and local is not None:
        return local / "Jarvis" / "diagnostics"
    return Path.home() / "Jarvis" / "diagnostics"
