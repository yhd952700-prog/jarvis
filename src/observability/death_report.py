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
from src.common.cli_value import argv_or_raise

import argparse
import json
import os
import shutil
import signal
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from src.common.iso_time import parse_iso_or_none as _parse_iso
from src._time import utc_now_iso_z as _now_iso
from src.common import observe_value as _ov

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


def _compact_ts(when: datetime | None = None) -> str:
    return (when or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")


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
        # fork/exec 窗口内 cmdline 可短暂为空（高负载 runner 实测）：
        # 进程仍在时有界重试，避免把活进程误报成无命令。
        command = []
        for _attempt in range(50):
            raw_cmdline = (proc / "cmdline").read_bytes()
            command = [part for part in raw_cmdline.decode("utf-8", "replace").split("\0") if part]
            if command or not proc.is_dir():
                break
            time.sleep(0.01)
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
    text = _ov.path_text(path)
    if text is None or not isinstance(lines, int) \
            or isinstance(lines, bool):
        return []
    try:
        with open(text, "rb") as fh:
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
    text = _ov.path_text(path)
    if text is None:
        return None
    try:
        data = json.loads(Path(text).read_text(encoding="utf-8"))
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

    判定唯一权威是 TS 核心 ``sidecar/src/death-diagnosis.ts``
    （IPC ``death.diagnosis``，dual-engine 113A）；本函数只提取
    typed facts（类别/在位布尔/数值事实/基础证据码/报错行在位）
    并按 verdict code 在本地回填 reason / killed_by /
    spawn_error / 日志报错行原文——这些文本不进 IPC。核心不可用
    fail-closed 抛错，绝不编造诊断。规则优先级（拉起失败 >
    planned > 干净退出 > 信号 > 非零退出 > 凭空消失）与
    SIGKILL+RSS≥90% 上限疑 OOM、SIGBUS 疑 mmap 写失败等口径
    全在 TS 核心，Python 旧判定已删。
    """
    from src.dual_engine.death_diagnosis import judge_diagnose

    tail = log_tail or []
    sig = signal_name or _signal_name(signal_number)
    # 基础证据按旧顺序预渲染：格式错误（如心跳年龄非数值）
    # 在旧位置抛出；其余证据/cause/follow_up 按 verdict code 回填。
    base_rendered: dict[str, str] = {}
    if rss_peak_kb is not None:
        base_rendered["rss_peak"] = f"RSS peak {rss_peak_kb} KB"
    if rss_limit_kb is not None:
        base_rendered["rss_limit"] = f"RSS limit {rss_limit_kb} KB"
    from src.common.heartbeat_value import heartbeat_age_seconds as _hb_age
    _age = _hb_age(heartbeat_age_seconds)
    if _age is not None:
        base_rendered["heartbeat"] = (
            f"last heartbeat {_age:.1f}s before death")
    if tail:
        base_rendered["log_tail"] = f"log tail {len(tail)} lines captured"

    verdict = judge_diagnose(
        death_kind=death_kind,
        planned=planned,
        reason_present=bool(reason),
        killed_by_present=bool(killed_by),
        spawn_error_present=bool(spawn_error),
        exit_code=exit_code,
        signal_number=signal_number,
        rss_peak_kb=rss_peak_kb,
        rss_limit_kb=rss_limit_kb,
        base_evidence=list(base_rendered),
        extract_error_line=lambda: _last_error_line(tail),
    )
    error_line = verdict.get("error_line")
    planned_cause = reason or "planned restart (no reason recorded)"
    sig_label = (
        f"{sig} (signal {signal_number})" if sig
        else f"signal {signal_number}")
    cause_by_code = {
        "spawn_failed": f"spawn failed: {spawn_error}",
        "planned": f"planned restart: {planned_cause}",
        "clean_exit": "clean exit (code 0)",
        "sigkill_known": (
            f"killed by SIGKILL (signal 9) from {killed_by}"),
        "sigkill_oom": (
            f"probable OOM-kill: SIGKILL with RSS peak {rss_peak_kb} KB "
            f">= 90% of limit {rss_limit_kb} KB"),
        "sigkill_unknown": (
            "killed by SIGKILL (signal 9) from an unknown sender"),
        "sigbus": (
            "killed by SIGBUS (signal 7): probable mmap write failure "
            "(disk quota exceeded / disk full on a WAL-backed store)"),
        "sigterm_known": (
            f"terminated by SIGTERM (signal 15) from {killed_by}"),
        "sigterm_unknown": "terminated by SIGTERM (signal 15)",
        "signal_error": f"killed by {sig_label}; last log error: {error_line}",
        "signal_plain": f"killed by {sig_label}",
        "exit_error": f"exit code {exit_code}; last log error: {error_line}",
        "exit_no_evidence": (
            f"exit code {exit_code} with no log evidence of the root cause"),
        "vanished_oom": (
            "process vanished with no exit status; probable OOM-kill "
            f"(RSS peak {rss_peak_kb} KB >= 90% of limit {rss_limit_kb} KB)"),
        "vanished_unknown": (
            "process vanished with no exit status, no signal and no "
            "log evidence"),
    }
    evidence_by_code = {
        **base_rendered,
        "spawn_error": f"spawn error: {spawn_error}",
        "planned": f"planned: {planned_cause}",
        "killed_by": f"killed_by: {killed_by}",
        "oom_no_killer": "no known killer; RSS near limit",
        "killer_unknown": "killer unknown; no in-process fault signature",
        "sigbus_signature": "SIGBUS is the R1-recorded quota-death signature",
        "killed_by_or_unknown": f"killed_by: {killed_by or 'unknown'}",
        "last_log_error": f"last log error: {error_line}",
        "exit_code": f"exit code {exit_code}",
        "log_no_error": "log tail has no error line",
        "no_exit_status": "no exit status available (process already gone)",
    }
    follow_up_by_code = {
        "spawn_check": (
            "check the spawn command, interpreter path and permissions"),
        "oom_dmesg": "confirm via dmesg / kernel log (oom-killer)",
        "sigkill_sender": (
            "identify the SIGKILL sender (operator / watchdog / "
            "OOM-killer)"),
        "sigkill_dmesg": "check dmesg for oom-killer activity",
        "quota_check": (
            "check disk quota (Errno 122) and free space on the "
            "data volume"),
        "log_check": (
            "check the process log tail for sqlite / mmap write errors"),
        "sigterm_sender": (
            "identify the SIGTERM sender (operator / supervisor / "
            "watchdog)"),
        "inspect_log": (
            "inspect the full process log (not just the last 50 lines)"),
        "reproduce": "reproduce with the same command and capture stderr",
        "vanished_dmesg": (
            "check dmesg / kernel log for oom-killer or segfault entries"),
        "vanished_heartbeat": (
            "check the watchdog log for the last probe result before "
            "the death"),
        "vanished_reboot": (
            "check whether the host rebooted (uptime / btime) around "
            "the death time"),
    }
    return {
        "located": bool(verdict["located"]),
        "cause": cause_by_code[verdict["cause_code"]],
        "confidence": verdict["confidence"],
        "evidence": [evidence_by_code[code]
                     for code in verdict["evidence_codes"]],
        "follow_up": [follow_up_by_code[code]
                      for code in verdict["follow_up_codes"]],
    }


def _derive_death_kind(
    *,
    planned: bool,
    exit_code: int | None,
    signal_number: int | None,
    spawn_error: str | None,
) -> str:
    """死亡类别判定同归 TS 核心（dual-engine 113A）；
    spawn_error 原文不进 IPC，只传在位布尔。"""
    from src.dual_engine.death_diagnosis import judge_derive_kind

    return judge_derive_kind(
        planned=planned,
        spawn_error_present=bool(spawn_error),
        exit_code=exit_code,
        signal_number=signal_number,
    )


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
    if proc is not None and started_at:
        # pid 复用防护：调用方已给出本进程启动时间，而 /proc 里同 pid
        # 活进程的启动时间相差悬殊时，那是另一个进程（死者 pid 被
        # 复用），其 command/cwd/RSS 峰值都不是死者的证据，整段忽略。
        # 监管器记录的 spawn 时刻与 /proc tick 推算的启动时间同进程
        # 内只差秒级，10 秒阈值不会误伤真同进程补齐。
        claimed_start = _parse_iso(started_at)
        proc_start = _parse_iso(proc["started_at"])
        if (claimed_start is not None and proc_start is not None
                and abs((claimed_start - proc_start).total_seconds()) > 10):
            proc = None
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
        # 心跳判定归 heartbeat_value：容器 at/ready/probe 绝不 repr 骑行。
        from src.common.heartbeat_value import heartbeat_text as _hb_text
        if last_heartbeat_at is None and sample.get("at"):
            last_heartbeat_at = _hb_text(sample["at"]) or None
        if last_heartbeat_content is None and "ready" in sample:
            _ready = sample["ready"]
            if isinstance(_ready, bool):
                _probe = _hb_text(sample.get("probe"))
                last_heartbeat_content = f"ready={_ready}" + (
                    f" probe={_probe}" if _probe else "")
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
    from src.common.heartbeat_value import heartbeat_text as _hb_text2
    last_heartbeat_at = _hb_text2(last_heartbeat_at) or None
    last_heartbeat_content = _hb_text2(
        last_heartbeat_content, limit=500) or None
    last_heartbeat_source = _hb_text2(last_heartbeat_source) or None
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


def _hb_age_text(value: Any) -> str:
    from src.common.heartbeat_value import heartbeat_age_seconds
    age = heartbeat_age_seconds(value)
    return "-" if age is None else f"{age:g}"


def render_summary(report: dict[str, Any]) -> str:
    """人读摘要（Markdown，与 JSON 同名 .md 落盘）。"""
    report = _ov.report_mapping(report)
    death = _ov.report_mapping(report.get("death"))
    rss = _ov.report_mapping(report.get("rss"))
    system = _ov.report_mapping(report.get("system"))
    heartbeat = _ov.report_mapping(report.get("last_heartbeat"))
    diagnosis = _ov.report_mapping(report.get("diagnosis"))
    lines = [
        f"# Death report: {_ov.bounded_text(report.get('name'), '-')} "
        f"(pid {report.get('pid') if isinstance(report.get('pid'), int) and not isinstance(report.get('pid'), bool) else '-'})",
        "",
        f"- report_id: `{report.get('report_id')}`",
        f"- kind: {report.get('kind')} / death: {death.get('kind')}",
        f"- planned: {report.get('planned')}",
        f"- started_at: {report.get('started_at')} / died_at: {report.get('died_at')} "
        f"/ uptime: {report.get('uptime_seconds')}s",
        f"- exit_code: {death.get('exit_code')} / signal: "
        f"{death.get('signal_name') or death.get('signal_number')}",
        f"- reason: {death.get('reason') or '-'} / killed_by: {death.get('killed_by') or '-'}",
        f"- command: {' '.join(_ov.text_list(report.get('command'))) or '-'}",
        f"- RSS peak: {rss.get('peak_kb')} KB / last: {rss.get('last_kb')} KB "
        f"/ limit: {rss.get('limit_kb')} KB",
        f"- loadavg: {system.get('loadavg')} / cpu_count: {system.get('cpu_count')} / "
        f"mem_available_kb: {(system.get('memory_kb') or {}).get('available_kb')} / "
        f"disk_free_bytes: {(system.get('disk') or {}).get('free_bytes')}",
        f"- last_heartbeat: {_ov.bounded_text(heartbeat.get('at'), '-')} "
        f"(age {_hb_age_text(heartbeat.get('age_seconds'))}s, "
        f"source {_ov.bounded_text(heartbeat.get('source'), '-')}) "
        f"content: {_ov.bounded_text(heartbeat.get('content'), '-')}",
        "",
        "## Diagnosis",
        "",
        f"- located: **{diagnosis.get('located')}** (confidence: {diagnosis.get('confidence')})",
        f"- cause: {diagnosis.get('cause')}",
    ]
    for item in _ov.text_list(diagnosis.get("evidence")):
        lines.append(f"- evidence: {item}")
    for item in _ov.text_list(diagnosis.get("follow_up")):
        lines.append(f"- follow_up: {item}")
    lines += ["", "## Log tail (last 50 lines)", "", "```"]
    lines.extend(_ov.text_list(report.get("log_tail")))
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
    directory = _ov.path_text(report_dir)
    judged_name = _ov.bounded_text(name, "")
    if directory is None or not judged_name or "/" in judged_name \
            or "\\" in judged_name or judged_name in (".", ".."):
        return None
    path = Path(directory) / f"{judged_name}-latest.json"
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
    args = parser.parse_args(argv_or_raise(argv))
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
