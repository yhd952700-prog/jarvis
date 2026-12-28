"""Vault secret_provider 真接线（Computer Terminal 唯一权威的凭证面）。

形态借 Hermes terminal 的 secret 注入面（MIT，Nous Research，登记见
src/integrations/hermes/SBOM-hermes.json 的 terminal 组件）：命令只
声明变量名（secret_names），值在执行瞬间从 vault 取、只进子进程
env、输出擦除，绝不落审批单/历史/日志/sidecar。

引用语义：secret_name 引用 vault 的 env 型条目（fields.name ==
secret_name，注入 fields.value）。解析走既有 credential 审批链
（src/ai/vault_runtime claim/finalize/complete，绑条目+Space+员工），
审批门不变：未批建/复用审批并拒绝执行（不烧 terminal 批准，调用方
在批准后凭同一 terminal approval_id 重试）；跨 Space 条目、锁定、
条目不存在、重名歧义一律 fail-closed。明文只存在于 lease.env 内存，
lease.close() 在执行返回后 complete claim（finalize 后 at-most-once）；
finalize 前任一失败（env 构建/finalize 错误或异常）一律 release
claim 恢复批准，绝不在途卡死。
"""
from __future__ import annotations

import logging
from typing import Dict, List

from src.common.close_context import CloseContextMixin

logger = logging.getLogger(__name__)


class VaultSecretBlockedError(PermissionError):
    """Vault 闸拒绝：code 在消息首段，绝不含明文。"""


class VaultSecretLease(CloseContextMixin):
    """已 finalize 的 vault 注入租约：env 只进子进程，close 收口 claim。"""

    def __init__(self, env: Dict[str, str], claim_ids: List[str],
                 agent_id: str) -> None:
        from src.common.terminal_value import env_map_or_none, terminal_id_or_none

        judged_env = env_map_or_none(env)
        judged_agent = terminal_id_or_none(agent_id)
        if judged_env is None or type(claim_ids) not in (list, tuple) \
                or len(claim_ids) > 64 \
                or any(terminal_id_or_none(c) is None for c in claim_ids) \
                or (claim_ids and judged_agent is None):
            raise ValueError("vault lease shape invalid")
        self.env = judged_env
        self._claim_ids = list(dict.fromkeys(
            terminal_id_or_none(c) for c in claim_ids))
        self._agent_id = judged_agent or ""
        self._closed = False

    def close(self) -> None:
        # Exact True only: a tampered "false" _closed read truthy
        # and claims never completed, env never cleared
        # (terminal-check-f).
        if self._closed is True:
            return
        self.env = {}
        if type(self._claim_ids) in (list, tuple) and self._claim_ids:
            from src.ai.vault_runtime import complete_vault_claims

            # Complete first: a failure keeps the claim ids so a
            # retry close can finish, never stuck closed-but-uncompleted.
            complete_vault_claims(self._claim_ids, agent_id=self._agent_id)
            self._claim_ids = []
        self._closed = True


def vault_secret_provider(space_id: str, names: List[str], *,
                          bot_key: str = "") -> VaultSecretLease:
    """secret_provider(space_id, names, bot_key=...) -> VaultSecretLease。

    bot_key 即 vault 审批绑定的员工身份（agent_id）；缺身份拒绝。
    """
    from src.common.session_value import secret_names_or_none
    from src.common.terminal_value import terminal_id_or_none

    agent_id = terminal_id_or_none(bot_key) or ""
    space_id = terminal_id_or_none(space_id) or ""
    wanted = secret_names_or_none(names)
    if wanted is None:
        raise VaultSecretBlockedError(
            "vault_secret_names_invalid: secret names shape invalid; "
            "command not executed")
    if not wanted:
        return VaultSecretLease({}, [], agent_id)
    if not agent_id:
        raise VaultSecretBlockedError(
            "vault_agent_required: secret injection needs bot identity "
            "bound to the credential approval; command not executed")
    if not space_id:
        raise VaultSecretBlockedError(
            "space_required: secret injection needs space_id; "
            "command not executed")

    from src.ai.vault_runtime import (
        finalize_vault_execution, inject_vault_refs_claimed,
        release_vault_claims)
    from src.gateway import vault as vault_mod

    from src.common.vault_value import vault_claim_ids, vault_code, vault_id
    try:
        entry_ids = vault_mod.find_env_entry_ids(wanted, space_id=space_id)
    except PermissionError as exc:
        raise VaultSecretBlockedError(
            f"{vault_code(str(exc))}: vault secret lookup blocked; "
            "command not executed") from exc
    except Exception as exc:  # noqa: BLE001 - 解析故障 fail-closed，不回明文
        logger.warning("vault env lookup failed agent=%s: %s",
                       agent_id, type(exc).__name__)
        raise VaultSecretBlockedError(
            "vault_unavailable: env secret lookup failed; "
            "command not executed") from exc

    if not isinstance(entry_ids, dict) or any(
            not vault_id(entry_ids.get(name)) for name in wanted):
        raise VaultSecretBlockedError(
            "vault_unavailable: env secret lookup failed; "
            "command not executed")
    refs = [{"entry_id": vault_id(entry_ids[name]), "field": "value",
             "inject_as": name} for name in wanted]
    exec_args, _secrets, error, claim_ids = inject_vault_refs_claimed(
        {}, refs, agent_id=agent_id, space_id=space_id,
        tool_name="bot_terminal")
    claim_ids = vault_claim_ids(claim_ids)
    if error is not None:
        code = vault_code(error.get("code"), "vault_use_not_approved") \
            if isinstance(error, dict) and \
            error.get("status") == "awaiting_approval" \
            else vault_code(error.get("code")) \
            if isinstance(error, dict) else "vault_unavailable"
        raise VaultSecretBlockedError(
            f"{code}: vault secret injection not approved/available; "
            "command not executed")
    # env 先构建再 finalize：注入结果缺名等构建失败在 finalize
    # 前 release 恢复批准，绝不 finalize 后抛错致 claim 永不
    # complete 在途卡死。明文仍只在内存 dict。
    try:
        if not isinstance(exec_args, dict):
            raise ValueError("vault env values invalid")
        # inject returns SecretStr (repr-masked str subclass); the
        # lease write-face judges exact str only, so unwrap to plain
        # str here -- before finalize, never after (a lease shape
        # failure post-finalize would strand the claim uncompleted).
        env = {}
        for name in wanted:
            raw = exec_args.get(name)
            if not isinstance(raw, str):
                raise ValueError("vault env values invalid")
            plain = str.__str__(raw)
            if "\x00" in plain:
                raise ValueError("vault env values invalid")
            env[name] = plain
        from src.common.terminal_value import env_map_or_none

        if env_map_or_none(env) is None:
            raise ValueError("vault env values invalid")
    except Exception as exc:  # noqa: BLE001 - 构建故障 fail-closed
        release_vault_claims(
            claim_ids, agent_id=agent_id,
            reason="vault_env_build_failed")
        logger.warning("vault env build failed agent=%s: %s",
                       agent_id, type(exc).__name__)
        raise VaultSecretBlockedError(
            "vault_unavailable: vault secret injection failed; "
            "command not executed") from exc
    try:
        finalize_error = finalize_vault_execution(
            claim_ids, agent_id=agent_id, space_id=space_id)
    except Exception as exc:  # noqa: BLE001 - finalize 故障 fail-closed
        # 未预期异常：release 恢复批准（已 finalize 的 release
        # 为 no-op，at-most-once 不破），绝不在途卡死。
        release_vault_claims(
            claim_ids, agent_id=agent_id,
            reason="vault_finalize_exception")
        logger.warning("vault finalize failed agent=%s: %s",
                       agent_id, type(exc).__name__)
        raise VaultSecretBlockedError(
            "vault_unavailable: vault approval finalize failed; "
            "command not executed") from exc
    if finalize_error is not None:
        # finalize 内部已 release；此处幂等重试，覆盖其
        # best-effort release 失败（tool_registry 同口径），
        # 批准恢复、重试复用同单，绝不在途卡死。
        release_vault_claims(
            claim_ids, agent_id=agent_id,
            reason="vault_finalize_failed")
        code = vault_code(finalize_error.get("code")) \
            if isinstance(finalize_error, dict) else "vault_unavailable"
        raise VaultSecretBlockedError(
            f"{code}: vault approval finalize failed; command not executed")
    return VaultSecretLease(env, claim_ids, agent_id)
