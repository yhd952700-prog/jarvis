"""结构化死亡报告：每次崩溃留一份机器可读的死因报告。

背景：网关 / runner / worker 崩溃后，死因常常只能靠人事后拼日志还原——
进程已死，RSS 峰值、心跳、最后日志、退出信号散落在各处，甚至根本没留
下。本模块是**唯一写盘口**：崩溃进程本身不写盘，写报告的是父进程侧
（内层监管 ``src.workers.process_supervisor`` 或外部看门狗
``scripts/run_watchdog.sh``），进程已死时仍能产出报告。

固定位置与 schema（看护 / 巡检脚本机器读取的契约）：
  目录：``$JARVIS_DEATH_REPORT_DIR``，缺省 ``$JARVIS_DATA_ROOT/death-reports``，
        再缺省 ``<workspace>/run/death-reports``，再缺省系统临时目录。
  文件：``<report-dir>/<name>-<pid>-<UTC紧凑时间戳>.json``（原子写盘）
        + 同名 ``.md`` 人读摘要
        + ``<report-dir>/<name>-latest.json`` 与 ``<name>-latest.md``
          （最新一份的原子替换副本）
  schema：``SCHEMA_VERSION = 1``；``validate_report()`` 校验必填字段与类型，
        巡检脚本可用 ``python -m src.observability.death_report validate``。

覆盖三类死亡：
  1. 网关进程死（看门狗发现无监听 + 无进程，或 RSS 冲高后主动替换）。
  2. runner / worker / scheduler 子进程死（内层监管侧写报告）。
  3. 看门狗触发的优雅重启（checkpoint + SIGTERM）：``planned=true`` 的报告，
     死因即替换原因（rss_limit / probe_miss / stale_package）。

诊断（``diagnose``）：``located=true`` 要求能说清“什么杀死了进程”（信号 /
退出码 / 计划内替换 / 拉起失败）并有证据支撑；``located=false`` 只留给
“进程凭空消失、连退出信息都没有”的情形，并附 ``follow_up``（查 dmesg /
内核日志 / 看门狗日志）。killer 身份未知不等于未定位——死因是 SIGKILL
本身，发送者身份是另一字段（``killed_by``，unknown 时照实写）。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from src.common.iso_time import parse_iso_datetime

SCHEMA_VERSION = 1
LOG_TAIL_LINES = 50
LOG_TAIL_MAX_BYTES = 256 * 1024
CONFIDENCES = ("certain", "probable", "suspected", "unknown")
DEATH_KINDS = (
    "spawn_failed",
    "planned_restart",
    "clean_exit",
    "signal",
    "exit_nonzero",
    "vanished",
)
PROCESS_KINDS = ("gateway", "runner", "worker", "scheduler", "watchdog", "other")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _compact_ts(when: datetime | None = None) -> str:
    return (when or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return parse_iso_datetime(value)
    except ValueError:
        return None


def _signal_name(number: int | None) -> str | None:
    if number is None:
        return None
    try:
        return signal.Signals(number).name
    except ValueError:
        return f"signal {number}"


def default_report_dir() -> Path:
    """死亡报告固定目录：显式 env > 数据根 > workspace > 系统临时目录。"""
    explicit = os.environ.get("JARVIS_DEATH_REPORT_DIR")
    if explicit:
        return Path(explicit)
    data_root = os.environ.get("JARVIS_DATA_ROOT") or os.environ.get("LIUHAO_DATA_DIR")
    if data_root:
        return Path(data_root) / "death-reports"
    workspace = os.environ.get("JARVIS_WORKSPACE_ROOT")
    if workspace:
        return Path(workspace) / "run" / "death-reports"
    return Path(tempfile.gettempdir()) / "jarvis-death-reports"


def collect_system_snapshot(path: Path | str | None = None) -> dict[str, Any]:
    """崩溃时刻的系统快照：loadavg / CPU / 内存 / 报告目录所在盘余量。"""
    loadavg: list[float] | None = None
    try:
        loadavg = [round(v, 2) for v in os.getloadavg()]
    except (AttributeError, OSError):
        loadavg = None
    memory: dict[str, int | None] = {
        "total_kb": None,
        "available_kb": None,
        "free_kb": None,
    }
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                if key in ("MemTotal", "MemAvailable", "MemFree"):
                    field = {
                        "MemTotal": "total_kb",
                        "MemAvailable": "available_kb",
                        "MemFree": "free_kb",
                    }[key]
                    memory[field] = int(rest.split()[0])
    except (OSError, ValueError, IndexError):
        pass
    disk: dict[str, int | None] = {"total_bytes": None, "free_bytes": None}
    try:
        usage = shutil.disk_usage(str(path or Path.cwd()))
        disk = {"total_bytes": usage.total, "free_bytes": usage.free}
    except OSError:
        pass
    return {
        "loadavg": loadavg,
        "cpu_count": os.cpu_count(),
        "memory_kb": memory,
        "disk": disk,
    }


def read_proc_snapshot(pid: int) -> dict[str, Any] | None:
    """读 /proc/<pid> 的启动参数 / cwd / RSS / 启动时间；进程已死返回 None。"""
    proc = Path(f"/proc/{pid}")
    if not proc.is_dir():
        return None
    try:
        raw_cmdline = (proc / "cmdline").read_bytes()
        command = [part for part in raw_cmdline.decode("utf-8", "replace").split("\0") if part]
        status: dict[str, str] = {}
        for line in (proc / "status").read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(":")
            status[key.strip()] = value.strip()
        rss_kb = int(status["VmRSS"].split()[0]) if "VmRSS" in status else None
        peak_kb = int(status["VmHWM"].split()[0]) if "VmHWM" in status else None
        stat = (proc / "stat").read_text(encoding="utf-8")
        # comm 可能含空格与括号：启动时间是右括号后的第 20 个字段。
        after_comm = stat[stat.rfind(")") + 1:].split()
        ppid = int(after_comm[1])
        start_ticks = int(after_comm[19])
        btime = 0
        for line in Path("/proc/stat").read_text(encoding="utf-8").splitlines():
            if line.startswith("btime "):
                btime = int(line.split()[1])
                break
        started_at = (
            datetime.fromtimestamp(btime + start_ticks / os.sysconf("SC_CLK_TCK"), tz=UTC)
            .isoformat()
            .replace("+00:00", "Z")
        )
        cwd = os.readlink(proc / "cwd")
    except (OSError, ValueError, IndexError, KeyError):
        return None
    return {
        "pid": pid,
        "ppid": ppid,
        "command": command,
        "cwd": cwd,
        "rss_kb": rss_kb,
        "peak_rss_kb": peak_kb,
        "started_at": started_at,
    }


def tail_log(path: Path | str | None, lines: int = LOG_TAIL_LINES) -> list[str]:
    """读日志文件最后 ``lines`` 行；文件缺失 / 不可读返回空列表。"""
    if not path:
        return []
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - LOG_TAIL_MAX_BYTES))
            chunk = fh.read().decode("utf-8", "replace")
    except OSError:
        return []
    text_lines = chunk.splitlines()
    return text_lines[-lines:] if lines > 0 else []


def read_sample_file(path: Path | str | None) -> dict[str, Any] | None:
    """读看门狗 per-port 采样文件（JSON）；缺失 / 损坏返回 None。"""
    if not path:
        return None
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _last_error_line(log_tail: list[str]) -> str | None:
    """日志尾里最后一条像报错的行（Traceback / Error / Exception / FATAL）。"""
    markers = ("Traceback", "Error", "Exception", "FATAL", "CRITICAL", "OOM", "Killed")
    for line in reversed(log_tail):
        if any(marker in line for marker in markers):
            return line.strip()[:300]
    return None


def diagnose(
    *,
    death_kind: str,
    planned: bool = False,
    reason: str | None = None,
    exit_code: int | None = None,
    signal_number: int | None = None,
    signal_name: str | None = None,
    killed_by: str | None = None,
    rss_peak_kb: int | None = None,
    rss_limit_kb: int | None = None,
    log_tail: list[str] | None = None,
    spawn_error: str | None = None,
    heartbeat_age_seconds: float | None = None,
) -> dict[str, Any]:
    """死因诊断：located 要求能说清“什么杀死了进程”并有证据支撑。

    规则（按优先级）：
    1. 拉起失败 → 定位，拉起错误本身就是死因。
    2. planned 替换 → 定位，死因即替换原因（调用方传入的 reason）。
    3. 干净退出 0 → 定位。
    4. 信号杀死 → 定位（死因是信号本身；killer 未知时照实写 + follow_up）。
       SIGKILL + RSS 峰值 ≥ 90% 上限 → probable OOM-kill；SIGBUS → probable
       mmap 写失败（磁盘配额 / 磁盘满，R1 实测根因）。
    5. 非零退出 + 日志尾有报错行 → 定位（probable，附最后报错行）。
    6. 非零退出 + 无日志证据 → 未定位。
    7. 进程凭空消失（无退出信息）→ RSS 峰值 ≥ 90% 上限时 probable OOM-kill，
       否则未定位。
    """
    tail = log_tail or []
    sig = signal_name or _signal_name(signal_number)
    evidence: list[str] = []
    follow_up: list[str] = []
    if rss_peak_kb is not None:
        evidence.append(f"RSS peak {rss_peak_kb} KB")
    if rss_limit_kb is not None:
        evidence.append(f"RSS limit {rss_limit_kb} KB")
    if heartbeat_age_seconds is not None:
        evidence.append(f"last heartbeat {heartbeat_age_seconds:.1f}s before death")
    if tail:
        evidence.append(f"log tail {len(tail)} lines captured")

    if spawn_error:
        return {
            "located": True,
            "cause": f"spawn failed: {spawn_error}",
            "confidence": "certain",
            "evidence": [*evidence, f"spawn error: {spawn_error}"],
            "follow_up": ["check the spawn command, interpreter path and permissions"],
        }
    if planned:
        cause = reason or "planned restart (no reason recorded)"
        return {
            "located": True,
            "cause": f"planned restart: {cause}",
            "confidence": "certain",
            "evidence": [*evidence, f"planned: {cause}"],
            "follow_up": [],
        }
    if death_kind == "clean_exit" or exit_code == 0:
        return {
            "located": True,
            "cause": "clean exit (code 0)",
            "confidence": "certain",
            "evidence": evidence,
            "follow_up": [],
        }
    if signal_number is not None:
        sig_label = f"{sig} (signal {signal_number})" if sig else f"signal {signal_number}"
        if signal_number == signal.SIGKILL:
            if killed_by:
                return {
                    "located": True,
                    "cause": f"killed by SIGKILL (signal 9) from {killed_by}",
                    "confidence": "certain",
                    "evidence": [*evidence, f"killed_by: {killed_by}"],
                    "follow_up": [],
                }
            if (
                rss_peak_kb is not None
                and rss_limit_kb is not None
                and rss_peak_kb >= 0.9 * rss_limit_kb
            ):
                return {
                    "located": True,
                    "cause": (
                        f"probable OOM-kill: SIGKILL with RSS peak {rss_peak_kb} KB "
                        f">= 90% of limit {rss_limit_kb} KB"
                    ),
                    "confidence": "probable",
                    "evidence": [*evidence, "no known killer; RSS near limit"],
                    "follow_up": ["confirm via dmesg / kernel log (oom-killer)"],
                }
            return {
                "located": True,
                "cause": "killed by SIGKILL (signal 9) from an unknown sender",
                "confidence": "certain",
                "evidence": [*evidence, "killer unknown; no in-process fault signature"],
                "follow_up": [
                    "identify the SIGKILL sender (operator / watchdog / OOM-killer)",
                    "check dmesg for oom-killer activity",
                ],
            }
        if signal_number == signal.SIGBUS:
            return {
                "located": True,
                "cause": (
                    "killed by SIGBUS (signal 7): probable mmap write failure "
                    "(disk quota exceeded / disk full on a WAL-backed store)"
                ),
                "confidence": "probable",
                "evidence": [*evidence, "SIGBUS is the R1-recorded quota-death signature"],
                "follow_up": [
                    "check disk quota (Errno 122) and free space on the data volume",
                    "check the process log tail for sqlite / mmap write errors",
                ],
            }
        if signal_number == signal.SIGTERM:
            cause = "terminated by SIGTERM (signal 15)"
            if killed_by:
                cause += f" from {killed_by}"
            else:
                follow_up.append("identify the SIGTERM sender (operator / supervisor / watchdog)")
            return {
                "located": True,
                "cause": cause,
                "confidence": "certain",
                "evidence": [*evidence, f"killed_by: {killed_by or 'unknown'}"],
                "follow_up": follow_up,
            }
        error_line = _last_error_line(tail)
        cause = f"killed by {sig_label}"
        if error_line:
            cause += f"; last log error: {error_line}"
            evidence.append(f"last log error: {error_line}")
        return {
            "located": True,
            "cause": cause,
            "confidence": "probable" if error_line else "certain",
            "evidence": evidence,
            "follow_up": [],
        }
    if exit_code is not None:
        error_line = _last_error_line(tail)
        if error_line:
            return {
                "located": True,
                "cause": f"exit code {exit_code}; last log error: {error_line}",
                "confidence": "probable",
                "evidence": [*evidence, f"exit code {exit_code}", f"last log error: {error_line}"],
                "follow_up": [],
            }
        return {
            "located": False,
            "cause": f"exit code {exit_code} with no log evidence of the root cause",
            "confidence": "unknown",
            "evidence": [*evidence, f"exit code {exit_code}", "log tail has no error line"],
            "follow_up": [
                "inspect the full process log (not just the last 50 lines)",
                "reproduce with the same command and capture stderr",
            ],
        }
    if rss_peak_kb is not None and rss_limit_kb is not None and rss_peak_kb >= 0.9 * rss_limit_kb:
        return {
            "located": True,
            "cause": (
                f"process vanished with no exit status; probable OOM-kill "
                f"(RSS peak {rss_peak_kb} KB >= 90% of limit {rss_limit_kb} KB)"
            ),
            "confidence": "probable",
            "evidence": [*evidence, "no exit status available (process already gone)"],
            "follow_up": ["confirm via dmesg / kernel log (oom-killer)"],
        }
    return {
        "located": False,
        "cause": "process vanished with no exit status, no signal and no log evidence",
        "confidence": "unknown",
        "evidence": evidence,
        "follow_up": [
            "check dmesg / kernel log for oom-killer or segfault entries",
            "check the watchdog log for the last probe result before the death",
            "check whether the host rebooted (uptime / btime) around the death time",
        ],
    }


def _derive_death_kind(
    *,
    planned: bool,
    exit_code: int | None,
    signal_number: int | None,
    spawn_error: str | None,
) -> str:
    if spawn_error:
        return "spawn_failed"
    if planned:
        return "planned_restart"
    if exit_code == 0:
        return "clean_exit"
    if signal_number is not None:
        return "signal"
    if exit_code is not None:
        return "exit_nonzero"
    return "vanished"


def build_report(
    *,
    kind: str,
    name: str,
    pid: int | None = None,
    ppid: int | None = None,
    command: list[str] | str | None = None,
    cwd: str | None = None,
    started_at: str | None = None,
    died_at: str | None = None,
    uptime_seconds: float | None = None,
    exit_code: int | None = None,
    signal_number: int | None = None,
    signal_name: str | None = None,
    death_kind: str | None = None,
    planned: bool = False,
    reason: str | None = None,
    killed_by: str | None = None,
    spawn_error: str | None = None,
    rss_peak_kb: int | None = None,
    rss_last_kb: int | None = None,
    rss_limit_kb: int | None = None,
    rss_sampled_at: str | None = None,
    last_heartbeat_at: str | None = None,
    last_heartbeat_content: Any = None,
    last_heartbeat_source: str | None = None,
    log_file: Path | str | None = None,
    log_tail: list[str] | None = None,
    log_lines: int = LOG_TAIL_LINES,
    system: dict[str, Any] | None = None,
    sample: dict[str, Any] | None = None,
    writer: str = "death_report",
) -> dict[str, Any]:
    """组装一份死亡报告（不写盘）。缺失字段尽量从 /proc 与采样文件补齐。"""
    if kind not in PROCESS_KINDS:
        raise ValueError(f"unknown process kind: {kind!r}")
    died_at = died_at or _now_iso()
    proc = read_proc_snapshot(pid) if pid is not None else None
    if proc is not None:
        command = command if command is not None else proc["command"]
        cwd = cwd or proc["cwd"]
        ppid = ppid if ppid is not None else proc["ppid"]
        started_at = started_at or proc["started_at"]
        rss_last_kb = rss_last_kb if rss_last_kb is not None else proc["rss_kb"]
        rss_peak_kb = max(
            [v for v in (rss_peak_kb, proc["peak_rss_kb"]) if v is not None], default=None
        )
    if sample:
        if pid is None and sample.get("pid") is not None:
            pid = int(sample["pid"])
        sample_peak = sample.get("peak_rss_kb")
        if sample_peak is not None:
            rss_peak_kb = max(
                [v for v in (rss_peak_kb, int(sample_peak)) if v is not None], default=None
            )
        if rss_last_kb is None and sample.get("rss_kb") is not None:
            rss_last_kb = int(sample["rss_kb"])
        if last_heartbeat_at is None and sample.get("at"):
            last_heartbeat_at = str(sample["at"])
        if last_heartbeat_content is None and "ready" in sample:
            last_heartbeat_content = f"ready={sample['ready']}" + (
                f" probe={sample['probe']}" if sample.get("probe") is not None else ""
            )
        if last_heartbeat_source is None:
            last_heartbeat_source = "watchdog-sample"
        if rss_sampled_at is None and sample.get("at"):
            rss_sampled_at = str(sample["at"])
    if isinstance(command, str):
        command = [command]
    started_dt = _parse_iso(started_at)
    died_dt = _parse_iso(died_at)
    if uptime_seconds is None and started_dt is not None and died_dt is not None:
        uptime_seconds = round((died_dt - started_dt).total_seconds(), 3)
    heartbeat_age: float | None = None
    heartbeat_dt = _parse_iso(last_heartbeat_at)
    if heartbeat_dt is not None and died_dt is not None:
        heartbeat_age = round(max(0.0, (died_dt - heartbeat_dt).total_seconds()), 3)
    if log_tail is None:
        log_tail = tail_log(log_file, log_lines) if log_file else []
    kind_death = death_kind or _derive_death_kind(
        planned=planned,
        exit_code=exit_code,
        signal_number=signal_number,
        spawn_error=spawn_error,
    )
    if kind_death not in DEATH_KINDS:
        raise ValueError(f"unknown death kind: {kind_death!r}")
    diagnosis = diagnose(
        death_kind=kind_death,
        planned=planned,
        reason=reason,
        exit_code=exit_code,
        signal_number=signal_number,
        signal_name=signal_name or _signal_name(signal_number),
        killed_by=killed_by,
        rss_peak_kb=rss_peak_kb,
        rss_limit_kb=rss_limit_kb,
        log_tail=log_tail,
        spawn_error=spawn_error,
        heartbeat_age_seconds=heartbeat_age,
    )
    report_id = f"{name}-{pid if pid is not None else 'nopid'}-{_compact_ts(died_dt)}"
    return {
        "schema_version": SCHEMA_VERSION,
        "report_id": report_id,
        "kind": kind,
        "name": name,
        "pid": pid,
        "ppid": ppid,
        "command": command,
        "cwd": cwd,
        "started_at": started_at,
        "died_at": died_at,
        "uptime_seconds": uptime_seconds,
        "planned": bool(planned),
        "death": {
            "kind": kind_death,
            "exit_code": exit_code,
            "signal_number": signal_number,
            "signal_name": signal_name or _signal_name(signal_number),
            "reason": reason,
            "killed_by": killed_by,
            "spawn_error": spawn_error,
        },
        "rss": {
            "peak_kb": rss_peak_kb,
            "last_kb": rss_last_kb,
            "limit_kb": rss_limit_kb,
            "sampled_at": rss_sampled_at,
        },
        "system": system if system is not None else collect_system_snapshot(),
        "last_heartbeat": {
            "at": last_heartbeat_at,
            "age_seconds": heartbeat_age,
            "content": last_heartbeat_content,
            "source": last_heartbeat_source,
        },
        "log_tail": log_tail,
        "log_file": str(log_file) if log_file else None,
        "diagnosis": diagnosis,
        "writer": writer,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    """校验一份报告是否符合 schema v1；返回错误列表（空 = 有效）。"""
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["report must be a JSON object"]
    if report.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    for key in (
        "report_id",
        "kind",
        "name",
        "died_at",
        "planned",
        "death",
        "rss",
        "system",
        "last_heartbeat",
        "log_tail",
        "diagnosis",
        "writer",
    ):
        if key not in report:
            errors.append(f"missing required field: {key}")
    if report.get("kind") not in PROCESS_KINDS:
        errors.append(f"kind must be one of {PROCESS_KINDS}")
    death = report.get("death")
    if not isinstance(death, dict):
        errors.append("death must be an object")
    elif death.get("kind") not in DEATH_KINDS:
        errors.append(f"death.kind must be one of {DEATH_KINDS}")
    rss = report.get("rss")
    if not isinstance(rss, dict):
        errors.append("rss must be an object")
    else:
        for key in ("peak_kb", "last_kb", "limit_kb"):
            if key not in rss:
                errors.append(f"missing required field: rss.{key}")
    system = report.get("system")
    if not isinstance(system, dict):
        errors.append("system must be an object")
    else:
        for key in ("loadavg", "cpu_count", "memory_kb", "disk"):
            if key not in system:
                errors.append(f"missing required field: system.{key}")
    heartbeat = report.get("last_heartbeat")
    if not isinstance(heartbeat, dict):
        errors.append("last_heartbeat must be an object")
    else:
        for key in ("at", "age_seconds", "content", "source"):
            if key not in heartbeat:
                errors.append(f"missing required field: last_heartbeat.{key}")
    if not isinstance(report.get("log_tail"), list):
        errors.append("log_tail must be a list")
    diagnosis = report.get("diagnosis")
    if not isinstance(diagnosis, dict):
        errors.append("diagnosis must be an object")
    else:
        if not isinstance(diagnosis.get("located"), bool):
            errors.append("diagnosis.located must be a boolean")
        if not isinstance(diagnosis.get("cause"), str) or not diagnosis.get("cause"):
            errors.append("diagnosis.cause must be a non-empty string")
        if diagnosis.get("confidence") not in CONFIDENCES:
            errors.append(f"diagnosis.confidence must be one of {CONFIDENCES}")
        if not isinstance(diagnosis.get("evidence"), list):
            errors.append("diagnosis.evidence must be a list")
        if not isinstance(diagnosis.get("follow_up"), list):
            errors.append("diagnosis.follow_up must be a list")
    return errors


def render_summary(report: dict[str, Any]) -> str:
    """人读摘要（Markdown，与 JSON 同名 .md 落盘）。"""
    death = report.get("death", {})
    rss = report.get("rss", {})
    system = report.get("system", {})
    heartbeat = report.get("last_heartbeat", {})
    diagnosis = report.get("diagnosis", {})
    lines = [
        f"# Death report: {report.get('name')} (pid {report.get('pid')})",
        "",
        f"- report_id: `{report.get('report_id')}`",
        f"- kind: {report.get('kind')} / death: {death.get('kind')}",
        f"- planned: {report.get('planned')}",
        f"- started_at: {report.get('started_at')} / died_at: {report.get('died_at')} "
        f"/ uptime: {report.get('uptime_seconds')}s",
        f"- exit_code: {death.get('exit_code')} / signal: "
        f"{death.get('signal_name') or death.get('signal_number')}",
        f"- reason: {death.get('reason') or '-'} / killed_by: {death.get('killed_by') or '-'}",
        f"- command: {' '.join(report.get('command') or []) or '-'}",
        f"- RSS peak: {rss.get('peak_kb')} KB / last: {rss.get('last_kb')} KB "
        f"/ limit: {rss.get('limit_kb')} KB",
        f"- loadavg: {system.get('loadavg')} / cpu_count: {system.get('cpu_count')} / "
        f"mem_available_kb: {(system.get('memory_kb') or {}).get('available_kb')} / "
        f"disk_free_bytes: {(system.get('disk') or {}).get('free_bytes')}",
        f"- last_heartbeat: {heartbeat.get('at')} "
        f"(age {heartbeat.get('age_seconds')}s, source {heartbeat.get('source')}) "
        f"content: {heartbeat.get('content')}",
        "",
        "## Diagnosis",
        "",
        f"- located: **{diagnosis.get('located')}** (confidence: {diagnosis.get('confidence')})",
        f"- cause: {diagnosis.get('cause')}",
    ]
    for item in diagnosis.get("evidence") or []:
        lines.append(f"- evidence: {item}")
    for item in diagnosis.get("follow_up") or []:
        lines.append(f"- follow_up: {item}")
    lines += ["", "## Log tail (last 50 lines)", "", "```"]
    lines.extend(report.get("log_tail") or [])
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def write_report(report_dir: Path | str, report: dict[str, Any]) -> Path:
    """原子写盘：JSON + .md 摘要 + <name>-latest.json/.md 副本；返回 JSON 路径。"""
    errors = validate_report(report)
    if errors:
        raise ValueError(f"invalid death report: {'; '.join(errors)}")
    directory = Path(report_dir)
    directory.mkdir(parents=True, exist_ok=True)
    name = str(report["name"])
    pid = report.get("pid")
    pid_part = str(pid) if pid is not None else "nopid"
    stamp = _compact_ts(_parse_iso(report.get("died_at")))
    filename = f"{name}-{pid_part}-{stamp}.json"
    json_path = directory / filename
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    tmp_path = directory / f".{filename}.tmp-{os.getpid()}"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        fh.write(payload)
    os.replace(tmp_path, json_path)
    summary = render_summary(report)
    md_path = json_path.with_suffix(".md")
    md_tmp = directory / f".{md_path.name}.tmp-{os.getpid()}"
    with open(md_tmp, "w", encoding="utf-8") as fh:
        fh.write(summary)
    os.replace(md_tmp, md_path)
    latest_path = directory / f"{name}-latest.json"
    latest_tmp = directory / f".{name}-latest.json.tmp-{os.getpid()}"
    with open(latest_tmp, "w", encoding="utf-8") as fh:
        fh.write(payload)
    os.replace(latest_tmp, latest_path)
    latest_md_path = directory / f"{name}-latest.md"
    latest_md_tmp = directory / f".{name}-latest.md.tmp-{os.getpid()}"
    with open(latest_md_tmp, "w", encoding="utf-8") as fh:
        fh.write(summary)
    os.replace(latest_md_tmp, latest_md_path)
    report["report_path"] = str(json_path)
    return json_path


def latest_report(report_dir: Path | str, name: str) -> dict[str, Any] | None:
    """读某程序的最新一份死亡报告；不存在返回 None。"""
    path = Path(report_dir) / f"{name}-latest.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError):
        return None


# -- CLI ---------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jarvis-death-report",
        description="Write, validate or read structured death reports "
        "(schema v1, see src/observability/death_report.py).",
    )
    sub = parser.add_subparsers(dest="mode", required=True)
    write = sub.add_parser("write", help="build and write one death report")
    write.add_argument("--kind", required=True, choices=list(PROCESS_KINDS))
    write.add_argument("--name", required=True)
    write.add_argument("--report-dir", default=None)
    write.add_argument("--pid", type=int, default=None)
    write.add_argument("--ppid", type=int, default=None)
    write.add_argument("--command", default=None)
    write.add_argument("--cwd", default=None)
    write.add_argument("--started-at", default=None)
    write.add_argument("--died-at", default=None)
    write.add_argument("--uptime-seconds", type=float, default=None)
    write.add_argument("--exit-code", type=int, default=None)
    write.add_argument("--signal", type=int, default=None, dest="signal_number")
    write.add_argument("--signal-name", default=None)
    write.add_argument("--death-kind", default=None, choices=list(DEATH_KINDS))
    write.add_argument("--planned", action="store_true")
    write.add_argument("--reason", default=None)
    write.add_argument("--killed-by", default=None)
    write.add_argument("--spawn-error", default=None)
    write.add_argument("--rss-peak-kb", type=int, default=None)
    write.add_argument("--rss-last-kb", type=int, default=None)
    write.add_argument("--rss-limit-kb", type=int, default=None)
    write.add_argument("--rss-sampled-at", default=None)
    write.add_argument("--log-file", default=None)
    write.add_argument("--log-lines", type=int, default=LOG_TAIL_LINES)
    write.add_argument("--sample-file", default=None)
    write.add_argument("--heartbeat-at", default=None)
    write.add_argument("--heartbeat-content", default=None)
    write.add_argument("--heartbeat-source", default=None)
    write.add_argument("--writer", default="death_report-cli")
    validate = sub.add_parser("validate", help="validate one report file against schema v1")
    validate.add_argument("--report", required=True)
    latest = sub.add_parser("latest", help="print the latest report for a program")
    latest.add_argument("--report-dir", default=None)
    latest.add_argument("--name", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.mode == "validate":
        try:
            report = json.loads(Path(args.report).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"invalid: cannot read report: {exc}", file=sys.stderr)
            return 1
        errors = validate_report(report)
        if errors:
            for error in errors:
                print(f"invalid: {error}", file=sys.stderr)
            return 1
        print(f"valid: {args.report}")
        return 0
    if args.mode == "latest":
        report_dir = Path(args.report_dir) if args.report_dir else default_report_dir()
        report = latest_report(report_dir, args.name)
        if report is None:
            print(f"no death report for {args.name} in {report_dir}", file=sys.stderr)
            return 1
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    report_dir = Path(args.report_dir) if args.report_dir else default_report_dir()
    sample = read_sample_file(args.sample_file)
    try:
        report = build_report(
            kind=args.kind,
            name=args.name,
            pid=args.pid,
            ppid=args.ppid,
            command=args.command,
            cwd=args.cwd,
            started_at=args.started_at,
            died_at=args.died_at,
            uptime_seconds=args.uptime_seconds,
            exit_code=args.exit_code,
            signal_number=args.signal_number,
            signal_name=args.signal_name,
            death_kind=args.death_kind,
            planned=args.planned,
            reason=args.reason,
            killed_by=args.killed_by,
            spawn_error=args.spawn_error,
            rss_peak_kb=args.rss_peak_kb,
            rss_last_kb=args.rss_last_kb,
            rss_limit_kb=args.rss_limit_kb,
            rss_sampled_at=args.rss_sampled_at,
            last_heartbeat_at=args.heartbeat_at,
            last_heartbeat_content=args.heartbeat_content,
            last_heartbeat_source=args.heartbeat_source,
            log_file=args.log_file,
            log_lines=args.log_lines,
            sample=sample,
            writer=args.writer,
        )
        path = write_report(report_dir, report)
    except ValueError as exc:
        print(f"cannot write death report: {exc}", file=sys.stderr)
        return 2
    print(str(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
