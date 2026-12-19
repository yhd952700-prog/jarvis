"""危险命令检测（Hermes approval/detection 直移植，MIT，见各文件头）。

纯算法：不读配置、不建审批、不执行。入口 detect_hardline_command /
detect_dangerous_command；风险分级与四档语义在
src.computer.terminal.risk。未移植：self_repo_guard（耦合 hermes_cli
自仓保护，JARVIS 自身保护已在 src/ai/runtime_self_protection）、
sudo_stdin（耦合 agent.secret_scope；sudo 恒问在 risk 层）。
"""
from src.computer.terminal.detection.patterns import (
    detect_dangerous_command,
    detect_hardline_command,
    hardline_scan_incomplete,
)

__all__ = [
    "detect_dangerous_command",
    "detect_hardline_command",
    "hardline_scan_incomplete",
]
