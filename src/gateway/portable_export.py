"""Owner 一键导出端点（S3-4 数据可携带补齐）。

``POST /v1/owner/export/portable``：Owner 专属（复用 ``owner.require_owner``
的门，非 Owner 一律 403），一键导出四类数据——记忆、文件、Bot 配置、
台账——为开放格式 ZIP（JSON/CSV/Markdown + 原文件 + manifest）。

导出逻辑在 ``src/portable_export`` 服务层：凭据哨兵命中即中止并回
人话原因（422），不产生任何导出内容；成功写一条身份审计（只记条数，
不记内容）。前端零改动：本端点是纯后端新增面。
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ..kernels.identity import get_identity_manager
from ..portable_export import assemble_export, build_zip_bytes
from ..portable_export.sentinel import CredentialSentinelError
from .account_context import AccountContext, deny, require_account_principal
from .owner import require_owner

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/owner", tags=["owner"])


class PortableExportRequest(BaseModel):
    include_files: bool = Field(True, description="是否带上用户名下的工作区文件")


@router.post("/export/portable")
def export_portable(
    payload: PortableExportRequest | None = None,
    context: AccountContext = Depends(require_account_principal),
) -> Response:
    """一键导出四类数据为开放格式 ZIP（Owner 专属）。"""
    require_owner(context)
    request = payload or PortableExportRequest()
    try:
        assembled = assemble_export(
            context, include_files=bool(request.include_files)
        )
    except CredentialSentinelError as exc:
        # fail-closed：只回人话原因（类别/文件/形态），不回命中原文。
        raise deny(422, "EXPORT_CREDENTIAL_DETECTED", str(exc)) from exc
    manifest = assembled.manifest
    try:
        get_identity_manager().record_event(
            action="owner.data.portable_export",
            actor=context.principal,
            target=context.principal,
            outcome="allowed",
            details={
                "format": manifest["format"],
                "format_version": manifest["format_version"],
                "totals": manifest["totals"],
                "include_files": bool(request.include_files),
            },
        )
    except Exception:  # noqa: BLE001 - 审计失败不阻断导出本身
        logger.warning("portable export audit record failed", exc_info=True)
    from datetime import datetime, timezone

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Response(
        content=build_zip_bytes(assembled),
        media_type="application/zip",
        headers={
            "Content-Disposition": (
                f'attachment; filename="jarvis-portable-export-{stamp}.zip"'
            )
        },
    )
