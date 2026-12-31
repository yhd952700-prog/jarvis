"""升级包文件级清单：生成、解析与逐项校验。

发布清单里的 ``releases[].files`` 记录升级包中每个文件的相对路径、SHA256
与字节数。整包 SHA256 只能证明「拿到的是发布者签名的那一坨字节」，证明不了
「这一坨字节里文件齐全」：构建时漏打包 ``src/gateway/chat.py``，整包哈希照样
对得上，安装后就是新旧代码混跑。所以 apply 前必须按文件级清单逐项比对：

* 清单里有、包内没有：拒绝（缺文件）；
* 包内有、清单里没有：拒绝（多出未声明文件）；
* 任一文件大小或内容哈希不符：拒绝。

以上任何一种都在修改任何文件之前拒绝，安装目录保持原状。

Dual-engine sole authority (147 batch A): file-manifest
judgement (entry shape, path presence, safe-relpath
outcome, sha256 hex shape, size validity, empty /
duplicate manifest, missing / extra / size / hash
problems in old order with truncation, checked-bytes
summary) lives ONLY in the TypeScript core
``sidecar/src/upgrade-file-manifest-judgement.ts``
(IPC ``upgrade.file_manifest``, global_legacy
envelope). This module is a thin adapter: it extracts
typed facts (entry shape, path state, equality
tokens, sort ranks, sha regex probe, size type/value,
conversion-error outcomes) and refills paths and
messages locally -- paths and sha values never cross
IPC. Core unavailable fails closed: the call raises
and the upgrade is refused. Narrowing: safe_relpath
path safety stays in ``src/upgrade/archive.py``
(shared security surface) and manifest digest / zip
reading stay Python data plane.
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from src.dual_engine import upgrade_file_manifest as _contract

from .archive import safe_relpath
from .errors import PackageValidationError

FILE_MANIFEST_SCHEMA = "jarvis.file-manifest/1"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class FileEntry:
    """清单中的一个文件：相对路径 + 内容 SHA256 + 字节数。"""

    path: str
    sha256: str
    size: int

    def to_dict(self) -> Dict[str, Any]:
        return {"path": self.path, "sha256": self.sha256, "size": self.size}


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    result = _contract.judge(method, "", params)
    return result if isinstance(result, dict) else {}


class _Tokens:
    """Equality tokens for path/sha values kept locally."""

    def __init__(self) -> None:
        self._map: dict[Any, int] = {}

    def token(self, value: Any) -> int:
        if value not in self._map:
            self._map[value] = len(self._map)
        return self._map[value]


def _kind_rank(values: list[Any]) -> list[dict[str, Any]]:
    """Kind + sort-rank facts per distinct value index.

    Str values rank among strs (Python sorted order),
    numeric (int/float/bool) among numerics; anything
    else is "other" and the TS core decides whether
    Python sorted() would have raised on the subset.
    """
    str_order = {
        v: i for i, v in enumerate(sorted(
            {v for v in values if isinstance(v, str)}))
    }
    num_order = {
        v: i for i, v in enumerate(sorted(
            {v for v in values
             if isinstance(v, (int, float)) and not isinstance(v, str)}))
    }
    facts = []
    for v in values:
        if isinstance(v, str):
            facts.append({"kind": "str", "rank": str_order[v]})
        elif isinstance(v, (int, float)):
            facts.append({"kind": "num", "rank": num_order[v],
                          "num": repr(float(v))})
        else:
            facts.append({"kind": "other", "rank": 0})
    return facts


# --- normalize -------------------------------------------------------


def _entry_fact(
    raw: Any, tokens: _Tokens, errors: dict[tuple[int, str], BaseException],
    index: int, refill: dict[str, Any],
) -> dict[str, Any]:
    fact: dict[str, Any] = {"is_dict": isinstance(raw, dict)}
    if not fact["is_dict"]:
        return fact
    try:
        path = raw.get("path")
    except Exception as exc:  # noqa: BLE001 - replayed verbatim
        errors[(index, "path_get")] = exc
        fact["error_step"] = "path_get"
        return fact
    refill["path"] = path
    if not isinstance(path, str):
        fact["path_state"] = "missing"
        return fact
    try:
        stripped = path.strip()
    except Exception as exc:  # noqa: BLE001
        errors[(index, "path_strip")] = exc
        fact["error_step"] = "path_strip"
        return fact
    if not stripped:
        fact["path_state"] = "missing"
        return fact
    try:
        normalized = safe_relpath(path.strip())
    except PackageValidationError as exc:
        fact["path_state"] = "unsafe"
        refill["unsafe_exc"] = exc
        return fact
    except Exception as exc:  # noqa: BLE001
        errors[(index, "safe_relpath")] = exc
        fact["error_step"] = "safe_relpath"
        fact["path_state"] = "ok"
        return fact
    fact["path_state"] = "ok"
    fact["path_token"] = tokens.token(normalized)
    refill["normalized"] = normalized
    try:
        sha256 = str(raw.get("sha256") or "").strip().lower()
    except Exception as exc:  # noqa: BLE001
        errors[(index, "sha")] = exc
        fact["error_step"] = "sha"
        return fact
    refill["sha256"] = sha256
    fact["sha_hex"] = bool(_HEX64.match(sha256))
    if not fact["sha_hex"]:
        return fact
    try:
        size = raw.get("size")
    except Exception as exc:  # noqa: BLE001
        errors[(index, "size_get")] = exc
        fact["error_step"] = "size_get"
        return fact
    refill["size"] = size
    if isinstance(size, bool):
        fact["size_kind"] = "bool"
        fact["size_value"] = str(int(size))
    elif isinstance(size, int):
        fact["size_kind"] = "int"
        fact["size_value"] = str(size)
    else:
        fact["size_kind"] = "other"
        fact["size_value"] = "0"
    return fact


def _normalize(
    raw_entries: Any, *, context: str, single: bool,
) -> List[FileEntry]:
    errors: dict[tuple[int, str], BaseException] = {}
    tokens = _Tokens()
    refills: list[dict[str, Any]] = []
    facts: list[dict[str, Any]] = []
    params: dict[str, Any] = {"single": single}
    iter_error_at = -1
    if single:
        raws = [raw_entries]
        params["is_list"] = True
        params["is_empty"] = False
    else:
        params["is_list"] = isinstance(raw_entries, list)
        if params["is_list"]:
            try:
                params["is_empty"] = not raw_entries
            except Exception as exc:  # noqa: BLE001
                errors[(-1, "list_truthy")] = exc
                params["list_error"] = True
                params["is_empty"] = False
            raws = []
            if not params.get("list_error") and not params["is_empty"]:
                iterator = iter(raw_entries)
                while True:
                    try:
                        raws.append(next(iterator))
                    except StopIteration:
                        break
                    except Exception as exc:  # noqa: BLE001
                        errors[(len(raws), "iter")] = exc
                        iter_error_at = len(raws)
                        break
        else:
            params["is_empty"] = False
            raws = []
    for index, raw in enumerate(raws):
        refill: dict[str, Any] = {"raw": raw}
        refills.append(refill)
        facts.append(_entry_fact(raw, tokens, errors, index, refill))
    params["entries"] = facts
    params["iter_error_at"] = iter_error_at
    result = _judge("normalize", params)
    outcome = result.get("outcome")
    if outcome == "ok":
        return [
            FileEntry(path=r["normalized"], sha256=r["sha256"],
                      size=r["size"])
            for r in refills
        ]
    index = int(result.get("index", -1))
    if outcome == "replay":
        step = str(result.get("step") or "")
        captured = errors.get((index, step))
        if captured is not None:
            raise captured
        raise PackageValidationError(f"{context} 条目转换失败")
    kind = str(result.get("kind") or "")
    refill = refills[index] if 0 <= index < len(refills) else {}
    if kind == "not_list":
        raise PackageValidationError(f"{context} 必须是非空数组")
    if kind == "not_dict":
        raise PackageValidationError(
            f"{context} 中含非对象条目：{refill.get('raw')!r}")
    if kind == "missing_path":
        raise PackageValidationError(f"{context} 中存在缺少 path 的条目")
    if kind == "unsafe_path":
        raise PackageValidationError(
            f"{context} 中的路径不安全：{refill.get('path')!r}"
            f"（{refill.get('unsafe_exc')}）"
        ) from refill.get("unsafe_exc")
    if kind == "sha":
        raise PackageValidationError(
            f"{context} 中 {refill.get('normalized')} 的 sha256 "
            "不是 64 位十六进制")
    if kind == "size":
        raise PackageValidationError(
            f"{context} 中 {refill.get('normalized')} 的 size 无效："
            f"{refill.get('size')!r}")
    if kind == "duplicate":
        raise PackageValidationError(
            f"{context} 中存在重复路径：{refill.get('normalized')}")
    raise PackageValidationError(f"{context} 文件级清单无效")


def normalize_entry(raw: Any, *, context: str) -> FileEntry:
    """把清单里的 ``{path, sha256, size}`` 转成 :class:`FileEntry`。"""
    return _normalize(raw, context=context, single=True)[0]


def normalize_entries(raw_entries: Any, *, context: str) -> List[FileEntry]:
    """校验并归一化整个文件级清单，拒绝空清单与重复路径。"""
    return _normalize(raw_entries, context=context, single=False)


def manifest_digest(entries: Iterable[FileEntry]) -> str:
    """对文件级清单做稳定摘要（顺序无关），用于记录证据。"""
    digest = hashlib.sha256()
    for entry in sorted(entries, key=lambda item: item.path):
        digest.update(entry.path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(entry.sha256.encode("ascii"))
        digest.update(b"\0")
        digest.update(str(entry.size).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def _sha256_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo):
    digest = hashlib.sha256()
    size = 0
    with archive.open(info, "r") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def build_file_manifest(archive: zipfile.ZipFile) -> List[Dict[str, Any]]:
    """从已打开的 ZIP 生成文件级清单（含清单文件自身）。"""
    entries: List[Dict[str, Any]] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        rel = safe_relpath(info.filename)
        sha256, size = _sha256_member(archive, info)
        entries.append({"path": rel, "sha256": sha256, "size": size})
    entries.sort(key=lambda item: item["path"])
    return entries


def build_file_manifest_for_zip(path: Path | str) -> List[Dict[str, Any]]:
    with zipfile.ZipFile(path, "r") as archive:
        return build_file_manifest(archive)


def _short_list(items: Sequence[str], limit: int = 5) -> str:
    head = ", ".join(items[:limit])
    return head + ("…" if len(items) > limit else "")


def verify_file_manifest(
    archive: zipfile.ZipFile,
    expected: Optional[Sequence[FileEntry]],
    *,
    source: str = "升级包",
) -> Dict[str, Any]:
    """逐项校验 ZIP 内容与文件级清单，返回可写进 ledger 的摘要。

    清单缺失时同样拒绝：没有文件级清单就无法证明包内文件齐全。
    """
    errors: dict[tuple[int, str], BaseException] = {}
    tokens = _Tokens()
    # Phase 0: expected presence / duplicate judgement.
    present_error = False
    try:
        present = bool(expected)
    except Exception as exc:  # noqa: BLE001
        errors[(-1, "present")] = exc
        present = True
        present_error = True
    expected_entries: list[Any] = []
    expected_facts: list[dict[str, Any]] = []
    iter_error_at = -1
    if present and not present_error:
        iterator = iter(expected)  # type: ignore[arg-type]
        while True:
            try:
                entry = next(iterator)
            except StopIteration:
                break
            except Exception as exc:  # noqa: BLE001
                errors[(len(expected_entries), "iter")] = exc
                iter_error_at = len(expected_entries)
                break
            index = len(expected_entries)
            expected_entries.append(entry)
            fact: dict[str, Any] = {}
            try:
                path = entry.path
                fact["token"] = tokens.token(path)
            except Exception as exc:  # noqa: BLE001
                errors[(index, "path")] = exc
                fact["error_step"] = "path"
                fact["token"] = -1
            expected_facts.append(fact)
    result = _judge("verify_expected", {
        "present": present,
        "present_error": present_error,
        "expected": expected_facts,
        "iter_error_at": iter_error_at,
    })
    if result.get("outcome") == "replay":
        step = str(result.get("step") or "")
        index = int(result.get("index", -1))
        captured = errors.get((index, step))
        if captured is not None:
            raise captured
        raise PackageValidationError(f"{source}的文件级清单无效")
    if result.get("outcome") == "error":
        if result.get("kind") == "missing_manifest":
            raise PackageValidationError(
                f"{source}缺少文件级清单（files）：无法确认包内文件齐全，"
                "已拒绝升级。请用新版 packaging/make_release.py "
                "重新生成发布清单。")
        index = int(result.get("index", -1))
        raise PackageValidationError(
            f"{source}的文件级清单存在重复路径："
            f"{expected_entries[index].path}")

    # Actual members: zip reading / safe_relpath stay local,
    # in the old order (first error raises immediately).
    actual_infos: list[Any] = []
    actual_paths: list[Any] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        rel = safe_relpath(info.filename)
        actual_infos.append(info)
        actual_paths.append(rel)

    expected_paths = [entry.path for entry in expected_entries]
    all_paths = expected_paths + actual_paths
    kind_rank = _kind_rank(all_paths)
    for i, fact in enumerate(expected_facts):
        fact.update(kind_rank[i])
    actual_facts: list[dict[str, Any]] = []
    for j, rel in enumerate(actual_paths):
        fact = {"token": tokens.token(rel)}
        fact.update(kind_rank[len(expected_paths) + j])
        actual_facts.append(fact)

    # Size / file_size / sha facts (conversion outcomes only;
    # the TS core decides order and verdicts).
    size_raw: list[Any] = []
    sha_raw: list[Any] = []
    for i, entry in enumerate(expected_entries):
        fact = expected_facts[i]
        # file_size of the surviving actual member, if any;
        # probed before entry.size (old evaluation order).
        match = None
        for j in range(len(actual_paths) - 1, -1, -1):
            if actual_facts[j]["token"] == fact["token"]:
                match = j
                break
        file_size = None
        if match is not None:
            try:
                file_size = int(actual_infos[match].file_size)
            except Exception as exc:  # noqa: BLE001
                errors[(match, "file_size")] = exc
                actual_facts[match]["file_size_error"] = "file_size"
            else:
                actual_facts[match]["file_size_value"] = str(file_size)
        try:
            size = entry.size
        except Exception as exc:  # noqa: BLE001
            errors[(i, "size")] = exc
            fact["size_error"] = "size"
            size_raw.append(None)
        else:
            size_raw.append(size)
            if match is not None and file_size is not None:
                try:
                    # Old code: int(info.file_size) != entry.size
                    fact["size_equal"] = not bool(file_size != size)
                except Exception as exc:  # noqa: BLE001
                    errors[(i, "size_eq")] = exc
                    fact["size_eq_error"] = "size_eq"
        try:
            sha_raw.append(entry.sha256)
        except Exception as exc:  # noqa: BLE001
            errors[(i, "sha")] = exc
            fact["sha_error"] = "sha"
            sha_raw.append(None)

    plan = _judge("verify_plan", {
        "expected": expected_facts, "actual": actual_facts})
    if plan.get("outcome") == "sort_error":
        _raise_sort_error(plan, expected_paths, actual_paths,
                          expected_facts, actual_facts)

    hashed: list[dict[str, Any]] = []
    actual_sha: dict[int, str] = {}
    for action in plan.get("actions", []):
        kind = action.get("kind")
        if kind == "replay":
            step = str(action.get("step") or "")
            index = int(action.get("index", -1))
            captured = errors.get((index, step))
            if captured is not None:
                raise captured
            raise PackageValidationError(f"{source}的文件级清单无效")
        if kind == "hash":
            ai = int(action["actual"])
            ei = int(action["expected"])
            digest, payload_len = _sha256_member(
                archive, actual_infos[ai])
            actual_sha[ai] = digest
            fact_h: dict[str, Any] = {
                "index": ai, "payload_len": str(payload_len)}
            if expected_facts[ei].get("sha_error"):
                # Plan replay action after this hash raises the
                # captured sha access error in old order.
                fact_h["sha_equal"] = True
                hashed.append(fact_h)
                continue
            try:
                # Old code: actual_sha != entry.sha256
                fact_h["sha_equal"] = not bool(digest != sha_raw[ei])
            except Exception as exc:  # noqa: BLE001
                errors[(ei, "sha_eq")] = exc
                fact_h["sha_eq_error"] = "sha_eq"
            if fact_h.get("sha_eq_error"):
                # Old order: compare raises right after hashing.
                raise errors[(ei, "sha_eq")]
            if fact_h.get("sha_equal") is False:
                try:
                    sha_raw[ei][:12]
                except Exception as exc:  # noqa: BLE001
                    # Old order: message slice raises in-loop,
                    # before later entries are touched.
                    raise exc
            hashed.append(fact_h)

    final = _judge("verify_final", {
        "expected": expected_facts, "actual": actual_facts,
        "hashed": hashed})
    if final.get("outcome") == "sort_error":
        _raise_sort_error(final, expected_paths, actual_paths,
                          expected_facts, actual_facts)
    if final.get("outcome") == "replay":
        step = str(final.get("step") or "")
        index = int(final.get("index", -1))
        captured = errors.get((index, step))
        if captured is not None:
            raise captured
        raise PackageValidationError(f"{source}的文件级清单无效")
    if final.get("outcome") == "problems":
        problems: list[str] = []
        for problem in final.get("problems", []):
            pkind = problem.get("kind")
            if pkind == "missing":
                shown = [str(expected_paths[int(i)])
                         for i in problem["shown"]]
                text = ", ".join(shown) + ("…" if problem["more"] else "")
                problems.append(
                    f"缺少 {problem['count']} 个文件（{text}）")
            elif pkind == "extra":
                shown = [str(actual_paths[int(i)])
                         for i in problem["shown"]]
                text = ", ".join(shown) + ("…" if problem["more"] else "")
                problems.append(
                    f"多出 {problem['count']} 个未声明文件（{text}）")
            elif pkind == "size":
                ei = int(problem["expected"])
                ai = int(problem["actual"])
                problems.append(
                    f"{expected_paths[ei]} 大小不符（清单 {size_raw[ei]}，"
                    f"实际 {actual_infos[ai].file_size}）")
            elif pkind == "hash":
                ei = int(problem["expected"])
                ai = int(problem["actual"])
                problems.append(
                    f"{expected_paths[ei]} 内容哈希不符"
                    f"（清单 {sha_raw[ei][:12]}…，"
                    f"实际 {actual_sha[ai][:12]}…）")
        raise PackageValidationError(
            f"{source}与文件级清单不一致，已拒绝升级"
            "（安装目录未做任何修改）："
            + "；".join(problems)
            + ("；等" if final.get("more") else "")
        )
    return {
        "schema": FILE_MANIFEST_SCHEMA,
        "files": int(final.get("files", 0)),
        "bytes": sum(entry.size for entry in expected_entries),
        "checked_bytes": int(final.get("checked_bytes", "0")),
        "digest": manifest_digest(expected_entries),
    }


def _raise_sort_error(
    result: dict[str, Any], expected_paths: list[Any],
    actual_paths: list[Any], expected_facts: list[dict[str, Any]],
    actual_facts: list[dict[str, Any]],
) -> None:
    """Replay Python sorted() TypeError on the named subset."""
    wanted = {f["token"] for f in expected_facts}
    actual_tokens = {f["token"] for f in actual_facts}
    subset = str(result.get("subset") or "")
    if subset == "missing":
        values = [p for p, f in zip(expected_paths, expected_facts, strict=True)
                  if f["token"] not in actual_tokens]
    elif subset == "extra":
        seen: dict[int, Any] = {}
        for p, f in zip(actual_paths, actual_facts, strict=True):
            seen[f["token"]] = p
        values = [p for tok, p in seen.items() if tok not in wanted]
    else:
        values = [p for p, f in zip(expected_paths, expected_facts, strict=True)
                  if f["token"] in actual_tokens]
    sorted(set(values))  # raises the old TypeError
    raise PackageValidationError("文件级清单路径不可排序")
