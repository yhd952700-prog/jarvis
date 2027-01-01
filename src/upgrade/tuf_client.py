"""python-tuf 整套官方用法单出口（逐面换开源 python-tuf 面）。

上游：theupdateframework/python-tuf 7.0.1，MIT OR Apache-2.0。
安全更新元数据唯一权威是官方 ``tuf.ngclient.Updater`` 全流程：
bootstrap root 信任锚 -> refresh() 按 root/timestamp/snapshot/targets
顺序验签、查过期与版本单调（防回滚/冻结/混搭）->
get_targetinfo() -> download_target() 按 targets 元数据验长度与哈希。
本模块只做 Jarvis 外壳：配置读取、状态如实上报、失败 fail-closed，
不自研任何元数据校验/序号水位/哈希比对逻辑。

未装 [tuf] extra 或未配置 TUF 仓库时 status 如实 not_ready，
绝不假绿；既有签名清单通道（manifest_trust）仍是现行发布通道，
待 TUF 仓库与 root 密钥托管落地后由本面整体接管并删旧面。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

ENV_METADATA_URL = "JARVIS_TUF_METADATA_URL"
ENV_TARGET_URL = "JARVIS_TUF_TARGET_URL"
ENV_ROOT_PATH = "JARVIS_TUF_ROOT_PATH"
ENV_METADATA_DIR = "JARVIS_TUF_METADATA_DIR"
ENV_TARGET_DIR = "JARVIS_TUF_TARGET_DIR"


class TufNotReady(RuntimeError):
    """TUF 未装/未配置/校验失败：fail-closed，不回落手写校验。"""


def _installed_version() -> str | None:
    try:
        from importlib.metadata import version

        return version("tuf")
    except Exception:
        return None


def tuf_status(env: dict[str, str] | None = None) -> dict[str, Any]:
    """前端/状态面：真装且配置齐才 ready，未装/未配如实报。"""
    source = os.environ if env is None else env
    installed = _installed_version()
    configured = {
        "metadata_url": bool(source.get(ENV_METADATA_URL)),
        "target_url": bool(source.get(ENV_TARGET_URL)),
        "root_path": bool(source.get(ENV_ROOT_PATH)),
    }
    ready = bool(installed) and all(configured.values())
    status: dict[str, Any] = {
        "engine": "python-tuf",
        "ready": ready,
        "version": installed,
        "configured": configured,
        "install": "pip install jarvis-ai-os[tuf]",
    }
    if not installed:
        status["error"] = "tuf not installed"
    elif not ready:
        missing = [k for k, v in configured.items() if not v]
        status["error"] = "TUF repository not configured: " + ",".join(missing)
    return status


def fetch_verified_target(
    target_path: str,
    *,
    metadata_dir: str | Path,
    metadata_base_url: str,
    target_dir: str | Path,
    target_base_url: str,
    bootstrap_root: bytes,
) -> Path:
    """官方 Updater 全流程下载并校验一个 target，返回本地路径。

    任一步失败（元数据验签/过期/回滚/target 哈希不符）都抛
    TufNotReady，绝不返回未校验文件。
    """
    try:
        from tuf.ngclient import Updater
    except Exception as exc:
        raise TufNotReady(f"tuf not installed: {exc}") from exc
    if not bootstrap_root:
        raise TufNotReady("bootstrap root metadata is required")
    metadata_path = Path(metadata_dir)
    targets_path = Path(target_dir)
    metadata_path.mkdir(parents=True, exist_ok=True)
    targets_path.mkdir(parents=True, exist_ok=True)
    try:
        updater = Updater(
            metadata_dir=str(metadata_path),
            metadata_base_url=metadata_base_url,
            target_dir=str(targets_path),
            target_base_url=target_base_url,
            bootstrap=bootstrap_root,
        )
        updater.refresh()
        info = updater.get_targetinfo(target_path)
        if info is None:
            raise TufNotReady(f"target not in TUF metadata: {target_path}")
        downloaded = updater.download_target(info)
    except TufNotReady:
        raise
    except Exception as exc:
        raise TufNotReady(
            f"TUF verification failed for {target_path}: "
            f"{type(exc).__name__}: {exc}") from exc
    return Path(downloaded)


def fetch_verified_target_from_env(
        target_path: str, env: dict[str, str] | None = None) -> Path:
    """按 JARVIS_TUF_* 配置走官方流程；配置缺失 fail-closed。"""
    source = os.environ if env is None else env
    status = tuf_status(source)
    if not status["ready"]:
        raise TufNotReady(status.get("error") or "TUF not ready")
    root_path = Path(source[ENV_ROOT_PATH])
    try:
        bootstrap = root_path.read_bytes()
    except OSError as exc:
        raise TufNotReady(f"bootstrap root unreadable: {exc}") from exc
    base = root_path.parent
    return fetch_verified_target(
        target_path,
        metadata_dir=source.get(ENV_METADATA_DIR) or base / "tuf-metadata",
        metadata_base_url=source[ENV_METADATA_URL],
        target_dir=source.get(ENV_TARGET_DIR) or base / "tuf-targets",
        target_base_url=source[ENV_TARGET_URL],
        bootstrap_root=bootstrap,
    )
