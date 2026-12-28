"""自升级策略：目标目录白名单、失败上限、以及「改了就拒绝出包」的显式清单。

Boss 要求这份清单能一眼看到，所以它放在 ``release-lock/policy.json`` 的
``package_refusal`` 字段里，代码只负责读取和执行，不在这里藏规则。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.common.upgrade_value import (
    clean_package_refusal,
    judged_cmd_path,
    judged_exact_int,
    judged_flag,
    read_bounded_json_file,
)

from . import paths


class PolicyError(RuntimeError):
    pass


@dataclass
class Policy:
    auto_upgrade_enabled: bool = False
    require_boss_approval: bool = True
    max_consecutive_failures: int = 3
    target_install_dir: str = str(paths.DEFAULT_TEST_INSTALL)
    target_data_dir: str = str(paths.DEFAULT_TEST_DATA)
    smoke_port: int = paths.DEFAULT_TEST_PORT
    stop_timeout_seconds: int = 60
    package_refusal: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # upgrade-check-f: flags fail closed even when validate() is
        # never called -- auto only on real True, Boss approval is
        # required unless explicitly real False ("false" is neither).
        self.auto_upgrade_enabled = judged_flag(self.auto_upgrade_enabled)
        self.require_boss_approval = self.require_boss_approval is not False

    def validate(self) -> None:
        if judged_exact_int(self.max_consecutive_failures, 1, 10) is None:
            raise PolicyError("max_consecutive_failures 必须在 1..10")
        if judged_exact_int(self.smoke_port, 1, 65535) is None:
            raise PolicyError("smoke_port 必须在 1..65535")
        if judged_exact_int(self.stop_timeout_seconds, 10, 600) is None:
            raise PolicyError("stop_timeout_seconds 必须在 10..600")
        if judged_cmd_path(self.target_install_dir) is None \
                or judged_cmd_path(self.target_data_dir) is None:
            raise PolicyError("目标目录不合法，已拒绝。")
        if clean_package_refusal(self.package_refusal) is None:
            raise PolicyError("policy.json 缺少 package_refusal.lock_files（拒绝出包清单）")
        # 目标目录必须是测试目录；这里会抛 UnsafeTargetError。
        paths.assert_safe_test_target(self.target_install_dir, self.target_data_dir)

    def to_dict(self) -> dict[str, Any]:
        self.__post_init__()
        return {
            "auto_upgrade_enabled": self.auto_upgrade_enabled,
            "require_boss_approval": self.require_boss_approval,
            "max_consecutive_failures": judged_exact_int(
                self.max_consecutive_failures, 1, 10),
            "target_install_dir": judged_cmd_path(
                self.target_install_dir) or "",
            "target_data_dir": judged_cmd_path(self.target_data_dir) or "",
            "smoke_port": judged_exact_int(self.smoke_port, 1, 65535),
            "stop_timeout_seconds": judged_exact_int(
                self.stop_timeout_seconds, 10, 600),
            "package_refusal": clean_package_refusal(
                self.package_refusal) or {},
        }


def load_policy(lock_dir: Path | None = None) -> Policy:
    # upgrade-check-f: bounded no-symlink read, duplicate keys refuse
    # (approval true->false last-wins is a bypass), neutral errors.
    from src.common.upgrade_value import judged_path_text
    lock_text = judged_path_text(lock_dir) if lock_dir is not None else None
    if lock_dir is not None and lock_text is None:
        raise PolicyError("policy.json 无法读取")
    base = Path(lock_text) if lock_text else paths.LOCK_DIR
    status, data = read_bounded_json_file(base / "policy.json")
    if status == "missing":
        raise PolicyError("缺少 policy.json")
    if status != "ok" or data is None:
        raise PolicyError("policy.json 无法读取")
    from src.common.policy_value import strict_bool, strict_int

    def _bool(name, default):
        value = strict_bool(data.get(name), default)
        if value is None:
            raise PolicyError(f"{name} 必须是 true/false")
        return value

    def _int(name, default):
        if name not in data:
            return default
        value = strict_int(data.get(name))
        if value is None:
            raise PolicyError(f"{name} 必须是整数")
        return value

    def _dir(name, default):
        value = judged_cmd_path(data.get(name, default))
        if value is None:
            raise PolicyError(f"{name} 必须是非空路径字符串")
        return value

    refusal = clean_package_refusal(data.get("package_refusal", {}))
    if refusal is None:
        raise PolicyError(
            "policy.json 缺少 package_refusal.lock_files（拒绝出包清单）")
    policy = Policy(
        auto_upgrade_enabled=_bool("auto_upgrade_enabled", False),
        require_boss_approval=_bool("require_boss_approval", True),
        max_consecutive_failures=_int("max_consecutive_failures", 3),
        target_install_dir=_dir(
            "target_install_dir", str(paths.DEFAULT_TEST_INSTALL)),
        target_data_dir=_dir(
            "target_data_dir", str(paths.DEFAULT_TEST_DATA)),
        smoke_port=_int("smoke_port", paths.DEFAULT_TEST_PORT),
        stop_timeout_seconds=_int("stop_timeout_seconds", 60),
        package_refusal=refusal,
    )
    policy.validate()
    return policy
