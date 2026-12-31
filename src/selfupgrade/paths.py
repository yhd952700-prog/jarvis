"""路径常量与「绝不碰线上安装/数据」的硬边界。"""

from __future__ import annotations

import os
from pathlib import Path

from ..common.uninstall_value import uninstall_path_text
from ..common.env_compat import (
    get_env,
    legacy_live_data_dir,
    legacy_live_install_dir,
    legacy_selfupgrade_state_root,
    legacy_test_data_roots,
    legacy_test_install_roots,
)
from ..common.policy_value import DOT_SEGMENTS

# 包根：开发机是仓库根，装机后是安装树根（其下同样有 src/）；按文件位置推算，
# 不写死任何盘符。JARVIS_REPO_ROOT 仍然优先，语义不变。
_DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(
    get_env("JARVIS_REPO_ROOT", str(_DEFAULT_REPO_ROOT)) or _DEFAULT_REPO_ROOT
)
LOCK_DIR = REPO_ROOT / "release-lock"
# 改名兼容：新名（JARVIS_SELFUPGRADE_STATE / D:\JarvisSelfUpgrade）优先；
# 未设且新目录不存在、旧目录存在时用旧目录（见 common.env_compat）。
_STATE_ENV = get_env("JARVIS_SELFUPGRADE_STATE")
if _STATE_ENV:
    STATE_ROOT = Path(_STATE_ENV)
else:
    _NEW_STATE_ROOT = Path(r"D:\JarvisSelfUpgrade")
    _LEGACY_STATE_ROOT = legacy_selfupgrade_state_root()
    STATE_ROOT = (
        _LEGACY_STATE_ROOT
        if (not _NEW_STATE_ROOT.exists() and _LEGACY_STATE_ROOT.exists())
        else _NEW_STATE_ROOT
    )

LIVE_INSTALL_DIR = Path(r"D:\Jarvis")
LIVE_DATA_DIR = Path(r"D:\JarvisData")
# 线上目录安全边界必须同时防新旧两个目录（见 common.env_compat）。
LEGACY_LIVE_INSTALL_DIR = legacy_live_install_dir()
LEGACY_LIVE_DATA_DIR = legacy_live_data_dir()

# 允许自装的测试根目录。任何不在这些根下的路径都拒绝。
# 新根 + 旧根都在白名单内（旧根只作回退，见 common.env_compat）。
TEST_INSTALL_ROOTS = (
    Path(r"D:\JarvisTest"),
    Path(r"D:\JarvisSmoke"),
) + legacy_test_install_roots()
TEST_DATA_ROOTS = (
    Path(r"D:\JarvisTestData"),
    Path(r"D:\JarvisSmoke"),
) + legacy_test_data_roots()

DEFAULT_TEST_INSTALL = Path(r"D:\JarvisTest")
DEFAULT_TEST_DATA = Path(r"D:\JarvisTestData")
DEFAULT_TEST_PORT = 18080


class UnsafeTargetError(RuntimeError):
    """目标目录碰到线上安装/数据，直接拒绝。"""


def _norm(path: str | Path) -> Path:
    # upgrade-check-f: resolve symlinks (a link under the test root
    # must not land on the live install) and refuse shadow spellings
    # (ADS colon, trailing dot/space, cmd-breaking quote/%/control).
    from ..common.upgrade_value import judged_cmd_path
    judged = uninstall_path_text(path)
    if judged is None or judged_cmd_path(judged) is None:
        raise UnsafeTargetError("目标目录不合法，已拒绝。")
    for segment in judged.replace("\\", "/").split("/"):
        if segment.endswith((".", " ")) and segment not in DOT_SEGMENTS:
            raise UnsafeTargetError("目标目录不合法，已拒绝。")
        if ":" in segment and not (
                len(segment) == 2 and segment[1] == ":"
                and segment[0].isalpha()):
            raise UnsafeTargetError("目标目录不合法，已拒绝。")
    return Path(os.path.realpath(judged))


def is_under(child: Path, parent: Path) -> bool:
    # Windows target semantics: casefolded parts (D:\\JARVIS is live).
    child_parts = [part.casefold() for part in child.parts]
    parent_parts = [part.casefold() for part in parent.parts]
    return len(child_parts) >= len(parent_parts) \
        and child_parts[:len(parent_parts)] == parent_parts


def assert_safe_test_target(install_dir: str | Path, data_dir: str | Path) -> tuple[Path, Path]:
    """只允许测试目录；线上目录及其子/父目录一律拒绝。"""
    install = _norm(install_dir)
    data = _norm(data_dir)

    for live in (
        LIVE_INSTALL_DIR,
        LIVE_DATA_DIR,
        LEGACY_LIVE_INSTALL_DIR,
        LEGACY_LIVE_DATA_DIR,
    ):
        live = _norm(live)
        for target, kind in ((install, "安装目录"), (data, "数据目录")):
            if is_under(target, live) or is_under(live, target):
                raise UnsafeTargetError(
                    f"{kind} {target} 与线上 {live} 重叠；自装只允许测试目录，已拒绝。"
                )

    if not any(is_under(install, _norm(root)) for root in TEST_INSTALL_ROOTS):
        raise UnsafeTargetError(
            f"安装目录 {install} 不在白名单 {[str(p) for p in TEST_INSTALL_ROOTS]} 内，已拒绝。"
        )
    if not any(is_under(data, _norm(root)) for root in TEST_DATA_ROOTS):
        raise UnsafeTargetError(
            f"数据目录 {data} 不在白名单 {[str(p) for p in TEST_DATA_ROOTS]} 内，已拒绝。"
        )
    return install, data


def state_dir() -> Path:
    return STATE_ROOT / "broker"


def evidence_dir() -> Path:
    return STATE_ROOT / "evidence"


def rescue_dir() -> Path:
    return STATE_ROOT / "rescue"
