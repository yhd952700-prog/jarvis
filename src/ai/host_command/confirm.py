"""「不可逆动作一次确认」的开关（默认开，可关，关闭必须留痕）。

老板 2026-11-11 的决定：全权模式下 ``format`` / ``diskpart`` / ``bcdedit`` /
递归强删 / 关机重启这类命令归入**一次确认**；用户可以在设置里把这一层也关掉，
但关闭动作本身要记审计（谁、何时）—— 那是 G3。

**默认值必须是开**：读不到配置、文件损坏、JSON 形状不对，一律按「要确认」
处理。权限开关的失败方向只能更严。

环境变量 ``JARVIS_HOST_COMMAND_CONFIRM=off`` 可强制关闭（运维/测试用，优先级
最高）；除此之外由设置页写入的数据目录文件决定。

两层确认（防诱导 §3.1，2026-11-13 起）：

* **一般危险命令层**（:func:`is_confirmation_enabled`）：可关。关掉后
  一般危险命令不再走一次确认（关闭本身记 G3）。
* **四件大事层**（:func:`is_big_action_confirmation_enabled`）：**恒为开，
  没有任何开关能关**。删文件 / 改代码 / 装软件 / 动系统设置永远要 Hughes
  先点头——确认开关关掉也不例外，全权模式也不例外。

注意：目前 ``danger.py`` 里的全部危险模式（format/diskpart/bcdedit/递归强删/
关机重启）同时都是四件大事，所以实践中一般层不再单独决定任何一条命令的
放行——它只决定审计里 ``confirm_state`` 写 ``required`` 还是
``disabled_by_setting``。开关本身保留：G3/G4 审计与设置页仍引用它，将来若
有“危险但不是四件大事”的命令，一般层会重新起作用。
"""

from __future__ import annotations
from src.common.policy_value import OFF_WORDS

import json
import os
from pathlib import Path
from typing import Any

from ...common.atomic_write import atomic_write_text, read_text_with_retry
from ...common.confirm_value import (MAX_SETTINGS_BYTES, env_value_echo,
                                     stored_switch_or_none,
                                     updated_by_or_none)
from ...common.singleton import ReloadableCache

#: 环境变量：``off`` / ``0`` / ``false`` / ``no`` 表示关闭确认。
ENV_VAR = "JARVIS_HOST_COMMAND_CONFIRM"

#: 设置页落盘文件的显式覆盖变量（测试用）。
SETTINGS_FILE_ENV = "JARVIS_HOST_COMMAND_CONFIRM_FILE"

_DEFAULT_SETTINGS_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "host_command_confirm.json"
)

_OFF_VALUES = OFF_WORDS

#: 读不到配置/文件损坏/JSON 形状不对时的缺省值。必须是「开」：
#: 确认开关的失败方向只能更严（模块文档顶部有老板 2026-11-11 的拍板口径）。
#: 具名常量而非字面量 —— 见 .semgrep/jarvis.yml B2（except 分支不得返回成功）。
_DEFAULT_CONFIRM_ENABLED = True

_cache: ReloadableCache[bool] = ReloadableCache()
reload = _cache.reload


def _settings_path() -> Path:
    from ...common.data_paths import resolve_store_path

    return Path(
        resolve_store_path(
            "host_command_confirm.json",
            _DEFAULT_SETTINGS_PATH,
            env_var=SETTINGS_FILE_ENV,
        )
    )


def _env_override() -> bool | None:
    """环境变量显式关闭时返回 ``False``；未设置/空值返回 ``None``（交给文件）。"""
    raw = os.environ.get(ENV_VAR)
    if raw is None or not raw.strip():
        return None
    from ...common.bool_value import parse_bool
    return parse_bool(raw, True)


def stored_enabled() -> bool:
    """设置页保存的值；缺失/损坏一律按「开」（``_DEFAULT_CONFIRM_ENABLED``）。"""
    payload: Any = None
    try:
        path = _settings_path()
        if path.stat().st_size > MAX_SETTINGS_BYTES:
            return _DEFAULT_CONFIRM_ENABLED
        # settings-check-e: judged document -- duplicate keys
        # last-wins flipped confirmation on->off.
        from ...common.settings_value import judged_settings_document

        payload = judged_settings_document(read_text_with_retry(path))
    except (FileNotFoundError, OSError, ValueError):
        payload = None  # 降级到 fail-closed 缺省，不在 except 里直接返回成功
    judged = stored_switch_or_none(payload)
    return _DEFAULT_CONFIRM_ENABLED if judged is None else judged


def is_confirmation_enabled() -> bool:
    """危险命令当前是否需要一次确认（默认 ``True``）。"""
    override = _env_override()
    if override is not None:
        return override
    return _cache.get(None, stored_enabled)


def is_big_action_confirmation_enabled() -> bool:
    """四件大事是否需要确认——**恒为 True，没有任何开关能关掉**。

    删文件 / 改代码 / 装软件 / 动系统设置永远要 Hughes 先点头（防诱导
    §3.1）。这一层不读环境变量、不读设置文件、不接受参数——写死 True，
    就是为了让“关掉确认”这件事永远够不着四件大事。broker 的第 2c 步
    凭这一层强制 DEFER。
    """
    return True


def set_confirmation_enabled(enabled: bool, *, updated_by: str = "") -> dict[str, Any]:
    """持久化开关；**立即生效**（确认不是权限放宽，不需要重启）。

    审计（G3/G4）由调用方写：这里拿不到可信的主体，也不该假装知道是谁。
    """
    import time

    # Only a real bool flips the confirmation switch:
    # set_confirmation_enabled("false") previously stored True
    # (shell-check 2026-12-26).
    if not isinstance(enabled, bool):
        raise ValueError("confirmation_enabled must be true/false")
    judged_by = updated_by_or_none(updated_by)
    if judged_by is None:
        raise ValueError("updated_by must be bounded text")
    updated_by = judged_by
    target = enabled
    path = _settings_path()
    # Whitelist only: extra keys (secret riding) never preserved.
    payload: dict[str, Any] = {}
    payload["confirmation_enabled"] = target
    payload["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    if updated_by:
        payload["updated_by"] = updated_by
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2))
    _cache.set(target)
    return describe()


def describe() -> dict[str, Any]:
    enabled = is_confirmation_enabled()
    return {
        "confirmation_enabled": enabled,
        "big_action_confirmation_enabled": is_big_action_confirmation_enabled(),
        "stored_enabled": stored_enabled(),
        "env_override": _env_override() is not None,
        "env_var": ENV_VAR,
        "env_value": env_value_echo(os.environ.get(ENV_VAR, "")),
        "categories": ["dangerous_command", "irreversible_delete"],
        "note": (
            "开启时，危险命令（格式化/分区/关机重启/递归强删）执行前要一次确认；"
            "关闭后不再询问，关闭动作本身会记入审计。"
            "四件大事（删文件/改代码/装软件/动系统设置）不受此开关影响，"
            "永远要先确认（big_action_confirmation_enabled 恒为 True）。"
        ),
    }
