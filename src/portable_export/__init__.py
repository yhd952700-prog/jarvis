"""数据可携带导出（S3-4 补齐）：四类开放格式一键导出 + 凭据哨兵。

见 ``service.py`` 的模块说明与 ``docs/portable-export-format.md``。
"""
from .sentinel import CredentialHit, CredentialSentinelError, scan_bytes
from .service import (
    FORMAT_NAME,
    FORMAT_VERSION,
    NEVER_EXPORT_BASENAMES,
    AssembledExport,
    ExportResult,
    ExportSources,
    assemble_export,
    build_zip_bytes,
    default_sources,
    run_export,
    strip_secret_fields,
    write_export_package,
)

__all__ = [
    "FORMAT_NAME",
    "FORMAT_VERSION",
    "NEVER_EXPORT_BASENAMES",
    "AssembledExport",
    "CredentialHit",
    "CredentialSentinelError",
    "ExportResult",
    "ExportSources",
    "assemble_export",
    "build_zip_bytes",
    "default_sources",
    "run_export",
    "scan_bytes",
    "strip_secret_fields",
    "write_export_package",
]
