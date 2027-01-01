"""技能包安装：zip / 目录 / 单文件的**安全落盘**，以及卸载与导出。

为什么单独一层
--------------
``skill_import`` 只负责"读懂一份清单"，不碰磁盘；``skill_runtime`` 只负责
"跑已经落盘的脚本"。中间这段最容易出事：解压、路径穿越、解压炸弹、半成品
残留、覆盖失败丢旧版本。这里把这段单独做严。

硬约束（与设计稿一致，不做"看起来支持"）
--------------------------------------
1. **防路径穿越**：每个条目规范化后必须是纯相对路径；``..``、绝对路径、盘符、
   符号链接（含 Windows reparse point）、控制字符、保留设备名一律**拒绝整包**，
   并报出是哪个条目。
2. **防解压炸弹**：条目数、单文件、解压后总量都有上限；边解边计数，超了立刻
   中止并删掉半成品。
3. **先暂存后提交**：全部解到 ``<data>/skills/.staging-*``，校验通过后才整体
   改名进 ``<data>/skills/<skill_id>``，绝不边解边写最终位置。
4. **失败回滚**：覆盖安装时先把旧目录改名成 ``.backup-*``；新目录就位失败就
   把旧目录改回来。任何异常都不会留下"半装好"的技能。

双引擎唯一权威（2026-12-19 第十批）：条目路径规范化、后缀白名单、
Windows 保留名、条目/单文件/总量上限、重复冲突与单文件/上传分类判定
只在 TS 核心 ``sidecar/src/skill-package-plan.ts``（OpenMausBot
electron/skill-folder-plan.mjs 真移植，Apache-2.0）；本模块只做
zip/目录读取、链接检查、解压与流式计数执行（上限由 TS 计划返回），
判定不再在 Python 复刻。核心不可用 fail-closed 拒装
（SkillPackageCoreError 503），绝不回落本地判定、绝不伪造放行。

诚实边界
--------
* 这里做的是**安装期**的文件校验；脚本**运行期**的隔离在 ``skill_runtime``，
  那是低完整性 + Job Object 的"受限执行"，不是沙箱。
* 文件扩展名白名单只能挡住明显可执行的投递（exe/dll/bat/lnk…），挡不住
  一个 ``.py`` 里写任意代码；能不能跑由 ``runtime.entrypoints`` 与 Boss 的
  首次授权决定。
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import tempfile
import uuid
import zipfile
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.common.atomic_write import atomic_write_bytes
from src.common.file_hash import sha256_file as _sha256_file
from src.common.install_value import (
    install_bytes,
    install_entrypoints,
    install_hashes,
    install_text,
)
from src.common.path_guard import resolve_guarded
from src.common.uninstall_value import uninstall_skill_id

from .skill_runtime import packages_dir

#: 包内被认作"清单"的文件（相对路径，大小写不敏感）。
_MANIFEST_NAMES = ("SKILL.md", "skill.json")


class SkillInstallError(ValueError):
    """安装失败。消息面向用户，必须能直接展示，并指明是哪个条目。"""


class SkillPackageCoreError(SkillInstallError):
    """Skill-package TS core unavailable; fail closed, refuse install.

    ``status`` mirrors the skill-draft adapter shape so gateway
    surfaces can report 503 honestly instead of a fabricated plan.
    """

    status = 503
    code = "skill_package_unavailable"


def _fail(message: str) -> None:
    raise SkillInstallError(message)


def _core_client():
    from src.dual_engine.skill_package import default_client

    return default_client()


def _call(method: str, params: dict, space_id=None):
    from src.dual_engine.skill_package import (
        SkillPackageRefusalError,
        envelope_space_id,
    )

    envelope = envelope_space_id(space_id)
    payload = dict(params)
    if space_id:
        payload["space_id"] = envelope
    try:
        return _core_client().call(method, envelope, payload)
    except SkillPackageRefusalError as exc:
        # Preserve the pre-port user-facing SkillInstallError contract.
        raise SkillInstallError(str(exc)) from exc
    except Exception as exc:  # transport boundary: fail closed
        raise SkillPackageCoreError(
            f"技能包安装判定核心不可用，拒绝安装：{exc}") from exc


def package_limits(space_id=None) -> Dict[str, int]:
    """Install limits from the TS core (sole authority); fail closed."""
    result = _call("package_limits", {}, space_id)
    return dict(result["limits"])


def _plan_entries(source: str, entries: List[Dict[str, Any]], space_id=None):
    result = _call(
        "plan_package_entries",
        {"source": source, "entries": entries},
        space_id,
    )
    return result["entries"], dict(result["limits"])


def _is_link_or_reparse(path: str) -> bool:
    """符号链接 / junction / reparse point 一律视为链接。"""
    try:
        if os.path.islink(path):
            return True
        stat = os.stat(path, follow_symlinks=False)
    except OSError:
        return False
    attributes = getattr(stat, "st_file_attributes", 0)
    return bool(attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _guarded(root: str, rel: str) -> Optional[str]:
    """唯一权威守卫：resolve_guarded 跨模块解析，严格在 root 之内。

    返回真实绝对路径；越界/空/UNC/设备名/等于 root 本身一律 None
    （fail-closed，调用方按自身口径拒绝）。判定不本地复刻。
    """
    if install_text(rel) is None or install_text(root) is None:
        return None
    try:
        resolved = resolve_guarded(rel, root)
    except Exception:  # WorkspaceViolation 等一律拒绝，不放行
        return None
    if os.path.realpath(resolved) == os.path.realpath(root):
        return None
    return resolved


def _sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _walk_files(root: str) -> List[str]:
    out: List[str] = []
    for current, dirs, names in os.walk(root, followlinks=False):
        for name in list(dirs):
            if _is_link_or_reparse(os.path.join(current, name)):
                _fail(f"目录「{os.path.join(current, name)}」是符号链接，拒绝安装。")
        for name in names:
            full = os.path.join(current, name)
            if _is_link_or_reparse(full):
                _fail(f"文件「{full}」是符号链接，拒绝安装。")
            out.append(os.path.relpath(full, root).replace("\\", "/"))
    return out


def _hash_files(root: str, files: Iterable[str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for rel in sorted(files):
        guarded = _guarded(root, rel)
        if guarded is None:
            _fail(f"文件「{rel}」落到了技能目录之外，拒绝安装。")
        out[rel] = _sha256_file(guarded)
    return out


def compute_package_hash(hashes: Dict[str, str]) -> str:
    judged = install_hashes(hashes)
    if judged is None:
        _fail("技能包文件哈希表不合法，拒绝安装。")
    payload = "".join(f"{rel}\0{digest}\n" for rel, digest in sorted(judged.items()))
    return _sha256_bytes(payload.encode("utf-8"))


# ---------------------------------------------------------------------- #
# 暂存包
# ---------------------------------------------------------------------- #
class StagedPackage:
    """已经解到临时目录、但还没进最终位置的一个技能包。

    用法::

        with stage_upload(name, data) as staged:
            staged.commit(skill_id, overwrite=True)
            ... 写技能登记 ...
        # 块内抛异常 → 自动回滚到安装前状态
    """

    def __init__(
        self,
        staging_root: str,
        origin: str,
        fmt: str,
        main_file: str,
        hint: str = "",
    ) -> None:
        # Shape judgement (install_value sole authority): container
        # origin/format/main/hint previously rode into manifest_name
        # repr and commit paths.
        if (install_text(staging_root) is None
                or install_text(origin, allow_empty=True) is None
                or install_text(fmt) is None
                or install_text(main_file) is None
                or install_text(hint, allow_empty=True) is None):
            _fail("技能包暂存信息不合法，拒绝安装。")
        self._staging_root = staging_root
        self.origin = origin
        self.format = fmt
        self.main_file = main_file
        self.hint = hint
        self.files: List[str] = []
        self.hashes: Dict[str, str] = {}
        self.package_hash = ""
        self._committed = False
        self._target = ""
        self._backup = ""

    @property
    def manifest_name(self) -> str:
        """给 ``parse_upload`` 用的文件名：带上包目录名，便于缺 ``name`` 时兜底。"""
        return f"{self.hint}/{self.main_file}" if self.hint else self.main_file

    # ---------------------------------------------------------------- #
    def __enter__(self) -> "StagedPackage":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:  # noqa: D105
        if exc_type is not None or not self._committed:
            self.rollback()
        return False

    @property
    def root(self) -> str:
        """Staged package directory (read-only; for install-time scans)."""
        return self._staging_root

    # ---------------------------------------------------------------- #
    def read_text(self) -> str:
        path = _guarded(self._staging_root, self.main_file)
        if path is None:
            raise SkillInstallError("技能清单路径越界，拒绝读取。")
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                text = handle.read(4 * 1024 * 1024 + 1)
            if len(text) > 4 * 1024 * 1024:
                raise SkillInstallError(
                    "技能清单超过 4 MB，拒绝安装；请精简清单后重试。")
            return text
        except UnicodeDecodeError as exc:
            raise SkillInstallError(
                "技能清单不是 UTF-8 文本，拒绝安装；"
                "请把清单文件转成 UTF-8 后重试。") from exc
        except OSError as exc:
            raise SkillInstallError(f"读取技能清单失败：{exc}") from exc

    def finalize(self, entrypoints: Optional[List[Dict[str, Any]]] = None) -> None:
        """统计文件、算哈希，并把每个入口脚本的 sha256 绑进去。"""
        judged = install_entrypoints(entrypoints)
        if judged is None:
            _fail("技能包入口声明不合法，拒绝安装。")
        self.files = sorted(_walk_files(self._staging_root))
        if not self.files:
            _fail("技能包里没有任何文件，拒绝安装。")
        self.hashes = _hash_files(self._staging_root, self.files)
        self.package_hash = compute_package_hash(self.hashes)
        for entry in judged:
            script = entry["script"]
            if script not in self.hashes:
                _fail(
                    f"runtime 声明的脚本「{script}」不在技能包里，"
                    "拒绝安装；请检查脚本路径是否相对包根目录。"
                )
            entry["script_sha256"] = self.hashes[script]

    # ---------------------------------------------------------------- #
    def commit(self, skill_id: str, *, overwrite: bool = False) -> str:
        """把暂存目录整体改名到 ``<data>/skills/<skill_id>``。"""
        if install_text(skill_id) is None:
            _fail("技能包标识不合法，拒绝安装。")
        target = _guarded(packages_dir(), skill_id)
        if target is None:
            _fail(f"技能包标识「{skill_id}」不合法，拒绝安装。")
        os.makedirs(packages_dir(), exist_ok=True)
        if os.path.exists(target):
            if overwrite is not True:
                _fail(f"已经存在技能包目录「{skill_id}」，未选择覆盖，安装已中止。")
            backup = f"{target}.backup-{uuid.uuid4().hex[:8]}"
            try:
                os.replace(target, backup)
            except OSError as exc:
                raise SkillInstallError(f"备份旧技能包失败：{exc}") from exc
            self._backup = backup
        try:
            os.replace(self._staging_root, target)
        except OSError as exc:
            if self._backup:
                try:
                    os.replace(self._backup, target)
                    self._backup = ""
                except OSError:  # pragma: no cover - 极端情况
                    pass
            raise SkillInstallError(f"技能包落位失败：{exc}") from exc
        self._target = target
        self._committed = True
        if self._backup:
            shutil.rmtree(self._backup, ignore_errors=True)
            self._backup = ""
        return target

    def rollback(self) -> None:
        """回到安装前状态：删新目录、还原旧目录、清暂存。"""
        shutil.rmtree(self._staging_root, ignore_errors=True)
        if self._committed and self._target:
            shutil.rmtree(self._target, ignore_errors=True)
        if self._backup and os.path.isdir(self._backup):
            try:
                os.replace(self._backup, self._target or "")
            except OSError:  # pragma: no cover - 尽力还原
                shutil.rmtree(self._backup, ignore_errors=True)
        self._backup = ""
        self._committed = False


def _new_staging() -> str:
    os.makedirs(packages_dir(), exist_ok=True)
    return tempfile.mkdtemp(prefix=".staging-", dir=packages_dir())


def _detect_content_root(root: str) -> Tuple[str, str, str]:
    """找出真正的包根目录、清单文件名与格式。

    允许 zip 里再套一层同名目录（``my-skill/SKILL.md``），但只允许**一层**，
    避免把结构不明的东西猜成技能。
    """
    for name in _MANIFEST_NAMES:
        if os.path.isfile(os.path.join(root, name)):
            fmt = "agent-skill" if name.lower() == "skill.md" else "jarvis-json"
            return root, name, fmt
    children = [
        child for child in os.listdir(root)
        if not child.startswith(".") and os.path.isdir(os.path.join(root, child))
    ]
    loose = [
        child for child in os.listdir(root)
        if not os.path.isdir(os.path.join(root, child)) and not child.startswith(".")
    ]
    if len(children) == 1 and not loose:
        inner = os.path.join(root, children[0])
        for name in _MANIFEST_NAMES:
            if os.path.isfile(os.path.join(inner, name)):
                fmt = "agent-skill" if name.lower() == "skill.md" else "jarvis-json"
                return inner, name, fmt
    names = " / ".join(_MANIFEST_NAMES)
    _fail(f"技能包里没有找到 {names}，无法识别为一个技能，拒绝安装。")
    raise AssertionError  # pragma: no cover - _fail 一定抛错


# ---------------------------------------------------------------------- #
# 三种来源：单文件 / 目录 / zip
# ---------------------------------------------------------------------- #
def _stage_single_file(filename: str, data: bytes, space_id=None) -> StagedPackage:
    plan = _call(
        "plan_single_file",
        {"filename": filename, "size": len(data)},
        space_id,
    )
    staging = _new_staging()
    try:
        # 单文件包保留原文件名：技能名可能来自文件名，不能强行改成 SKILL.md。
        main = plan["main"]
        main_path = _guarded(staging, main)
        if main_path is None:
            _fail(f"文件「{main}」落到了技能目录之外，拒绝安装。")
        atomic_write_bytes(main_path, data)
        staged = StagedPackage(
            staging,
            filename or main,
            plan["format"],
            main,
            hint=plan["hint"],
        )
        staged.finalize()
        return staged
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def stage_upload(filename: str, data: bytes, space_id=None) -> StagedPackage:
    """按扩展名分派：``.zip`` 走安全解包，``.md`` / ``.json`` 走单文件。

    分类判定在 TS 核心（classify_upload）；核心不可用 fail-closed。
    """
    if install_text(filename, allow_empty=True) is None:
        _fail("技能包文件名不合法，拒绝安装。")
    data = install_bytes(data)
    if data is None:
        _fail("技能包内容不合法，拒绝安装。")
    kind = _call(
        "classify_upload",
        {"filename": filename or "", "mode": "upload"},
        space_id,
    )["kind"]
    if kind == "zip":
        return _stage_zip(filename, data, space_id)
    return _stage_single_file(filename, data, space_id)


def _stage_zip(filename: str, data: bytes, space_id=None) -> StagedPackage:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise SkillInstallError(f"「{filename}」不是有效的 zip 文件：{exc}") from exc

    staging = _new_staging()
    total = 0
    try:
        infos = archive.infolist()
        # Entry skeleton only (raw name/kind/declared size): the TS
        # core judges the whole package before anything is written.
        skeleton = []
        for info in infos:
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                kind = "link"
            elif info.flag_bits & 0x1:
                kind = "encrypted"
            elif info.is_dir():
                kind = "dir"
            else:
                kind = "file"
            skeleton.append(
                {"raw": info.filename, "kind": kind, "size": info.file_size}
            )
        planned, limits = _plan_entries("zip", skeleton, space_id)
        rel_by_raw = {}
        for entry in planned:
            rel_by_raw.setdefault(entry["raw"], []).append(entry["rel"])
        for info in infos:
            if info.is_dir():
                continue
            rel = rel_by_raw[info.filename].pop(0)
            target = _guarded(staging, rel)
            if target is None:
                _fail(f"条目「{info.filename}」解压后落到了技能目录之外，拒绝整包安装。")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            written = 0
            try:
                with archive.open(info) as source, open(target, "wb") as sink:
                    while True:
                        chunk = source.read(64 * 1024)
                        if not chunk:
                            break
                        written += len(chunk)
                        total += len(chunk)
                        # Streaming enforcement of the TS plan limits:
                        # a lying zip header is caught on actual bytes.
                        if written > limits["max_file_bytes"]:
                            _fail(
                                f"条目「{info.filename}」解压后超过单文件上限 "
                                f"{limits['max_file_bytes'] // (1024 * 1024)} MB，已中止并清理半成品。"
                            )
                        if total > limits["max_total_bytes"]:
                            _fail(
                                f"压缩包解压后总量超过 {limits['max_total_bytes'] // (1024 * 1024)} MB，"
                                "已中止并清理半成品。"
                            )
                        sink.write(chunk)
            except SkillInstallError:
                raise
            except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
                _fail(f"解压条目「{info.filename}」失败：{exc}")
            if _is_link_or_reparse(target):
                _fail(f"条目「{info.filename}」解压后是链接，拒绝整包安装。")

        root, main_file, fmt = _detect_content_root(staging)
        hint = ""
        if root != staging:
            hint = os.path.basename(root)
            # 套了一层的包：把内层内容整体上移，删掉空壳目录。
            for name in os.listdir(root):
                shutil.move(os.path.join(root, name), os.path.join(staging, name))
            shutil.rmtree(root, ignore_errors=True)
        staged = StagedPackage(staging, filename, fmt, main_file, hint=hint)
        staged.finalize()
        return staged
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    finally:
        archive.close()


def stage_directory(source: str, space_id=None) -> StagedPackage:
    """从一个本机目录暂存技能包；链接、越界、超限一律拒绝。"""
    if install_text(source) is None:
        _fail("技能包目录路径不合法，拒绝安装。")
    source = os.path.abspath(source)
    if not os.path.isdir(source):
        _fail(f"目录「{source}」不存在。")
    if _is_link_or_reparse(source):
        _fail(f"目录「{source}」是链接，请选择真实目录。")
    staging = _new_staging()
    try:
        # Filesystem shape extraction only: hidden entries skipped,
        # links refused on sight; entry judgement is the TS plan.
        # __pycache__ is interpreter-generated bytecode from
        # running the package's own scripts, not package content:
        # staging it made a previously-run directory uninstallable
        # (.pyc outside the entry allowlist). Zip entries keep
        # the strict judgement; only the directory walk skips it.
        found: List[Tuple[str, str, int]] = []
        for current, dirs, names in os.walk(source, followlinks=False):
            for name in list(dirs):
                full = os.path.join(current, name)
                if name == "__pycache__":
                    dirs.remove(name)
                    continue
                if _is_link_or_reparse(full):
                    _fail(f"目录「{full}」是符号链接，拒绝安装。")
                if name.startswith("."):
                    dirs.remove(name)
            for name in names:
                full = os.path.join(current, name)
                if name.startswith("."):
                    continue
                if _is_link_or_reparse(full):
                    _fail(f"文件「{full}」是符号链接，拒绝安装。")
                rel = os.path.relpath(full, source).replace("\\", "/")
                found.append((rel, full, os.path.getsize(full)))
        planned, _limits = _plan_entries(
            "directory",
            [
                {"raw": rel, "kind": "file", "size": size}
                for rel, _full, size in found
            ],
            space_id,
        )
        for (rel, full, _size), entry in zip(found, planned):
            target = _guarded(staging, entry["rel"])
            if target is None:
                _fail(f"文件「{rel}」落到了技能目录之外，拒绝安装。")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(full, target)
        root, main_file, fmt = _detect_content_root(staging)
        hint = ""
        if root != staging:
            hint = os.path.basename(root)
            for name in os.listdir(root):
                shutil.move(os.path.join(root, name), os.path.join(staging, name))
            shutil.rmtree(root, ignore_errors=True)
        staged = StagedPackage(staging, source, fmt, main_file, hint=hint)
        staged.finalize()
        return staged
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def stage_path(path: str, space_id=None) -> StagedPackage:
    """本机路径安装：目录按目录走，``.zip`` / ``.md`` / ``.json`` 按文件读。"""
    if install_text(path) is None:
        _fail("技能包路径不合法，拒绝安装。")
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.isdir(path):
        return stage_directory(path, space_id)
    if not os.path.isfile(path):
        _fail(f"路径「{path}」既不是文件也不是目录。")
    kind = _call(
        "classify_upload",
        {"filename": os.path.basename(path), "mode": "path"},
        space_id,
    )["kind"]
    # 上限读：与上传面同口径（TS 核心限额唯一权威），超大本机文件
    # 不整读进内存再被计划拒绝。zip 压缩体允 max_total+4MiB（同
    # skills._upload_read_limit），单文件允 max_file_bytes。
    limits = package_limits(space_id)
    cap = (limits["max_total_bytes"] + 4 * 1024 * 1024
           if kind == "zip" else limits["max_file_bytes"])
    with open(path, "rb") as handle:
        data = handle.read(cap + 1)
    if len(data) > cap:
        _fail(f"文件「{os.path.basename(path)}」超过安装上限，已拒绝。")
    return stage_upload(os.path.basename(path), data, space_id)


# ---------------------------------------------------------------------- #
# 卸载 / 导出
# ---------------------------------------------------------------------- #
def _package_target(skill_id: str) -> Optional[str]:
    """Uninstall/read target: single-segment id, never through a link.

    A symlink alias must not delete or expose the sibling victim dir
    it points at (uninstall-check probe), and a nested id must not
    reach another skill's subdir.
    """
    judged = uninstall_skill_id(skill_id)
    if judged is None:
        return None
    lexical = os.path.join(packages_dir(), judged)
    if _is_link_or_reparse(lexical):
        return None
    return _guarded(packages_dir(), judged)


def uninstall(skill_id: str) -> bool:
    """删除技能包目录；返回是否真的删掉了东西。"""
    target = _package_target(skill_id)
    if target is None or not os.path.isdir(target):
        return False
    shutil.rmtree(target, ignore_errors=True)
    return not os.path.isdir(target)


def installed_dir(skill_id: str) -> Optional[str]:
    target = _package_target(skill_id)
    if target is None:
        return None
    return target if os.path.isdir(target) else None


def read_installed_files(skill_id: str, space_id=None) -> Dict[str, bytes]:
    """读已安装技能的全部文件（分享导出用）。

    条目判定仍经 TS 核心 export 计划；打包/签名/清单归
    ``skill_share`` 唯一权威——无签名 zip 导出已删除，不留第二条路。
    """
    root = installed_dir(skill_id)
    if not root:
        label = skill_id if install_text(skill_id) is not None else "?"
        _fail(f"技能「{label}」没有已安装的包目录，无法导出。")
    files = _walk_files(root)
    # 真实大小进计划判定（旧实现传 size=0，超限包导出时整读进内存）；
    # 读取再按计划限额 cap+1 复核，防计划后文件被换大。
    sizes = {}
    for rel in files:
        guarded = _guarded(root, rel)
        if guarded is None:
            _fail(f"文件「{rel}」落到了技能目录之外，拒绝导出。")
        sizes[rel] = os.path.getsize(guarded)
    _planned, limits = _plan_entries(
        "export",
        [{"raw": rel, "kind": "file", "size": sizes[rel]} for rel in files],
        space_id,
    )
    out: Dict[str, bytes] = {}
    total = 0
    for rel in files:
        guarded = _guarded(root, rel)
        if guarded is None:
            _fail(f"文件「{rel}」落到了技能目录之外，拒绝导出。")
        with open(guarded, "rb") as handle:
            data = handle.read(limits["max_file_bytes"] + 1)
        if len(data) > limits["max_file_bytes"]:
            _fail(f"文件「{rel}」超过单文件上限，拒绝导出。")
        total += len(data)
        if total > limits["max_total_bytes"]:
            _fail("技能包总量超过上限，拒绝导出。")
        out[rel] = data
    return out
