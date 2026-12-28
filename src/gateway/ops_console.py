"""Ops console HTTP plane (S3-4 OPS line, backend only).

Prefix /v1/ops. UI layer waits for A3 (spec section 3 item 32);
this file is backend/data plane only -- zero frontend changes.

Auth: Owner-only (root check inside, same pattern as distill), plus
the human-sovereignty gate mounted in main.py. A5 lock: while the
ops console is locked, every endpoint except lock status/unlock is
refused with 423. All control/lock/takeover actions are audited in
src.ai.ops_console.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, StrictBool

from src.ai import ops_console as ops
from src.common.filter_value import enum_filter


class ControlIn(BaseModel):
    action: str = Field(..., max_length=40)
    amount: Optional[float] = Field(
        default=None, gt=0, allow_inf_nan=False)


class BalanceIn(BaseModel):
    alert_ratio: Optional[float] = Field(
        default=None, ge=0, le=1, allow_inf_nan=False)
    spend_cap: Optional[float] = Field(
        default=None, ge=0, allow_inf_nan=False)
    auto_recharge: Optional[StrictBool] = None


class PasswordIn(BaseModel):
    password: str = Field(..., min_length=1, max_length=200)


class SetPasswordIn(BaseModel):
    password: str = Field(..., min_length=6, max_length=256)
    current_password: Optional[str] = Field(default=None, max_length=256)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 store: Optional[ops.OpsStateStore] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/ops", tags=["ops-console"])
    _store = store

    def _get_store() -> ops.OpsStateStore:
        return _store or ops.get_ops_store()

    def _guard(viewer: Any, *, allow_locked: bool = False) -> None:
        if not _is_root(viewer):
            raise HTTPException(status_code=403, detail={
                "code": "not_owner", "message": "Only the owner can use the ops console"})
        if not allow_locked and _get_store().lock_record()["locked"]:
            raise HTTPException(status_code=423, detail={
                "code": "ops_locked", "message": "The ops console is locked. Unlock it first."})

    def _actor(viewer: Any) -> str:
        from .approvals import _principal

        return _principal(viewer) or "owner"

    def _owner_credential_exists(actor: str) -> bool:
        try:
            from .auth import resolve_secret_store
            return resolve_secret_store().credential_for(actor) is not None
        except Exception:  # noqa: BLE001 - unreadable store = no credential
            return False

    def _verify_owner_credential(actor: str, password: str) -> bool:
        try:
            from .auth import resolve_secret_store, verify_credential
            record = resolve_secret_store().credential_for(actor)
            return bool(record) and verify_credential(password, record)
        except Exception:  # noqa: BLE001
            return False

    @router.get("/layer0")
    def get_layer0(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        payload = ops.layer0()
        assert set(payload.keys()) == ops.LAYER0_KEYS
        ops.assert_owner_clean(payload)
        return payload

    @router.get("/fleet")
    def get_fleet(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.fleet_view(store=_get_store())

    @router.get("/inbox")
    def get_inbox(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.inbox_view()

    @router.get("/unit-cost")
    def get_unit_cost(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.unit_cost_view()

    @router.get("/routing")
    def get_routing(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        payload = ops.routing_view()
        text = str(payload)
        # Second line of defence: no key material fragments in payload.
        for marker in ("api_key", "sk-", "secret"):
            if marker in text and marker != "api_key":
                raise HTTPException(status_code=500, detail="routing payload failed cleanliness check")
        return payload

    @router.post("/control/{bot_id}")
    def post_control(bot_id: str, body: ControlIn, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        try:
            return ops.control_bot(bot_id, body.action, actor=_actor(viewer),
                                   amount=body.amount, store=_get_store())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={
                "code": "invalid_control",
                "message": "控制请求不合法"}) from exc

    @router.get("/balance-alerts")
    def get_balance(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.balance_alerts(store=_get_store())

    @router.put("/balance-alerts/{provider}")
    def put_balance(provider: str, body: BalanceIn, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        try:
            result = _get_store().set_balance_config(
                provider, alert_ratio=body.alert_ratio,
                spend_cap=body.spend_cap,
                auto_recharge=body.auto_recharge)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={
                "code": "invalid_balance_config",
                "message": "余额提醒配置不合法"}) from exc
        ops._audit("ops.balance.set_flag", _actor(viewer),
                   provider=result["provider"])
        return result

    @router.get("/ledger/drilldown")
    def get_drilldown(bot: Optional[str] = Query(default=None),
                      task: Optional[str] = Query(default=None),
                      model: Optional[str] = Query(default=None),
                      key_id: Optional[str] = Query(default=None),
                      since: Optional[str] = Query(default=None),
                      until: Optional[str] = Query(default=None),
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.drilldown(bot=bot, task=task, model=model, key_id=key_id,
                             since=since, until=until)

    @router.get("/ledger/export")
    def get_export(format: str = Query(default="json"),
                   bot: Optional[str] = Query(default=None),
                   task: Optional[str] = Query(default=None),
                   model: Optional[str] = Query(default=None),
                   key_id: Optional[str] = Query(default=None),
                   since: Optional[str] = Query(default=None),
                   until: Optional[str] = Query(default=None),
                   viewer: Any = Depends(dependency)) -> Response:
        _guard(viewer)
        # enum-check: unknown format used to silently export
        # JSON; judgement via filter_value.enum_filter.
        try:
            format = enum_filter(format, ("json", "csv")) or "json"
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_format",
                        "message": "format 只能是 json 或 csv。"})
        result = ops.export_drilldown(format, bot=bot, task=task, model=model,
                                      key_id=key_id, since=since, until=until)
        return Response(content=result["content"], media_type=result["content_type"])

    @router.get("/bots/{bot_id}/observe")
    def get_observe(bot_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.observe_bot(bot_id, store=_get_store())

    @router.post("/bots/{bot_id}/takeover")
    def post_takeover(bot_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.takeover_bot(bot_id, actor=_actor(viewer), store=_get_store())

    @router.post("/bots/{bot_id}/release")
    def post_release(bot_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.release_bot(bot_id, actor=_actor(viewer), store=_get_store())

    @router.get("/replay/{task_id}")
    def get_replay(task_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.replay_task(task_id)

    @router.get("/lock/status")
    def get_lock_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer, allow_locked=True)
        status = ops.lock_status(store=_get_store())
        # 批3：解锁凭据归一主人凭据；password_set 表示"有路可解锁"。
        owner_cred = _owner_credential_exists(_actor(viewer))
        status["credential_source"] = (
            "owner" if owner_cred else
            "legacy_ops" if status["password_set"] else "none")
        status["password_set"] = bool(owner_cred or status["password_set"])
        return status

    @router.post("/lock")
    def post_lock(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        try:
            return ops.lock_console(actor=_actor(viewer), can_unlock=_owner_credential_exists(_actor(viewer)), store=_get_store())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={
                "code": "ops_lock_no_password",
                "message": "主人凭据尚未设置，先设置主人凭据再锁定（防锁死）"}) from exc

    @router.post("/unlock")
    def post_unlock(body: PasswordIn, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer, allow_locked=True)
        try:
            return ops.unlock_console(body.password, actor=_actor(viewer), verifier=lambda pw: _verify_owner_credential(_actor(viewer), pw), store=_get_store())
        except ops.OpsLockRateLimited as exc:
            raise HTTPException(status_code=429, detail={
                "code": "ops_lock_rate_limited",
                "message": "解锁失败次数太多，请约 %d 秒后再试"
                           % exc.retry_after_seconds}) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail={
                "code": "ops_lock_bad_password",
                "message": "主人凭据不正确"}) from exc

    # b85: settings set/clear buttons connect to the unified owner
    # credential (batch3 retirement of the independent ops password
    # left these buttons calling deleted routes -> 404). Setting here
    # sets the owner credential itself (login + unlock share it);
    # no second password store is revived.
    @router.post("/lock/set-password")
    def post_set_lock_password(body: SetPasswordIn,
                               viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)  # root + not locked
        actor = _actor(viewer)
        if _owner_credential_exists(actor):
            if not body.current_password or not _verify_owner_credential(
                    actor, body.current_password):
                raise HTTPException(status_code=403, detail={
                    "code": "ops_lock_bad_password",
                    "message": "当前主人凭据不正确，未修改"})
        from .auth import resolve_secret_store
        if not resolve_secret_store().set_credential(actor, body.password):
            raise HTTPException(status_code=500, detail={
                "code": "credential_store_failed",
                "message": "主人凭据保存失败，未生效"})
        _get_store().clear_legacy_password()
        ops._audit("ops.lock.set_password", actor)
        return {"ok": True, "credential_source": "owner",
                "password_set": True}

    @router.post("/lock/clear-password")
    def post_clear_lock_password(body: PasswordIn,
                                 viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)  # root + not locked: cannot clear while locked
        actor = _actor(viewer)
        if _owner_credential_exists(actor):
            if not _verify_owner_credential(actor, body.password):
                raise HTTPException(status_code=403, detail={
                    "code": "ops_lock_bad_password",
                    "message": "当前主人凭据不正确，未解除"})
            from .auth import resolve_secret_store
            if not resolve_secret_store().remove_credential(actor):
                raise HTTPException(status_code=500, detail={
                    "code": "credential_store_failed",
                    "message": "主人凭据解除失败，未生效"})
        elif not ops.lock_status(store=_get_store())["password_set"]:
            raise HTTPException(status_code=400, detail={
                "code": "ops_lock_no_password",
                "message": "尚未设置主人凭据，无可解除"})
        else:
            # Legacy-only hash: verify via unlock path semantics.
            try:
                ops.unlock_console(body.password, actor=actor,
                                   store=_get_store())
            except PermissionError as exc:
                raise HTTPException(status_code=403, detail={
                    "code": "ops_lock_bad_password",
                    "message": "当前锁密码不正确，未解除"}) from exc
            except ops.OpsLockRateLimited as exc:
                raise HTTPException(status_code=429, detail={
                    "code": "ops_lock_rate_limited",
                    "message": "失败次数太多，请约 %d 秒后再试"
                               % exc.retry_after_seconds}) from exc
        _get_store().clear_legacy_password()
        ops._audit("ops.lock.clear_password", actor)
        return {"ok": True, "credential_source": "none",
                "password_set": False}

    @router.get("/daily-summary")
    def get_daily(day: Optional[str] = Query(default=None),
                  viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        from src.tasks.daily_summary import build_daily_summary

        payload = build_daily_summary(_actor(viewer), day=day)
        ops.assert_owner_clean(payload)
        return payload

    @router.post("/daily-summary/generate")
    def post_daily(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        from src.tasks.daily_summary import run_daily_summary

        return run_daily_summary(_actor(viewer))

    @router.get("/token-efficiency/weekly")
    def get_weekly(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.weekly_token_report()

    @router.get("/token-efficiency/ranking")
    def get_ranking(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.bot_ranking()

    # Backend-D five-item status: the settings ops surface reads this
    # single channel (document/voice/retention/cost/chaos), honest tiers.
    @router.get("/backend-d-status")
    def get_backend_d_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.backend_d_status(store=_get_store())

    # Chaos drill: isolated temp-dir stand-ins only, never real data.
    @router.post("/chaos-drill")
    def post_chaos_drill(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        return ops.run_and_record_chaos_drill(
            store=_get_store(), actor=_actor(viewer))

    # Cost anomaly: per-bot daily known-price spike judgement
    # (descriptive-stats core); unknown price never counted as 0.
    # Scan is read-only; scan-and-pause pauses spiking bots through
    # the ops single ledger (audited in control_bot).
    @router.get("/cost-anomaly")
    def get_cost_anomaly(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        from src.ai.cost_anomaly import scan_cost_anomaly

        rows, truncated = ops._cost_anomaly_usage_rows()
        return scan_cost_anomaly(rows, rows_truncated=truncated)

    @router.post("/cost-anomaly/scan-and-pause")
    def post_cost_anomaly_pause(
            viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        from src.ai.cost_anomaly import scan_and_pause

        rows, truncated = ops._cost_anomaly_usage_rows()
        return scan_and_pause(
            rows, rows_truncated=truncated,
            actor=_actor(viewer), store=_get_store())

    # Deletion proof verification: recompute digest + audit-ledger
    # lookup + Space/principal binding; owner-only, fail-closed.
    @router.post("/deletion-proof/verify")
    def post_deletion_proof_verify(
            body: Dict[str, Any],
            viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        from src.reliability.deletion_proof import verify_deletion_proof

        proof = body.get("proof") if isinstance(body, dict) else None
        if not isinstance(proof, dict):
            raise HTTPException(status_code=400, detail={
                "code": "proof_required",
                "message": "A deletion proof object is required"})
        return verify_deletion_proof(
            proof,
            expected_space_id=body.get("expected_space_id"),
            expected_principal=body.get("expected_principal"))

    @router.get("/chaos-drill/last")
    def get_chaos_drill_last(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _guard(viewer)
        report = _get_store().last_chaos_drill()
        return {"report": report,
                "count": _get_store().chaos_drill_count()}

    return router


__all__ = ["build_router"]
