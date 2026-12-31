"""jcode 集成负测：隔离/遥测关/工具名单/Key 不落 argv/不在位 fail-closed。"""
import hashlib
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.ai.tools.jcode_tool import (
    ALLOWED_TOOLS, JCODE_TARBALL_SHA256, JcodeCodingTool,
    JcodeUnavailable, build_argv, build_env, space_home,
    verify_tarball_sha256,
)


def test_env_telemetry_off_and_proxy_passthrough(tmp_path):
    env = build_env(home=tmp_path / "h", workdir=tmp_path / "w",
                    api_key="k-test",
                    parent_env={"PATH": "/bin", "https_proxy": "http://p",
                                "HOME": "/root", "SECRET_X": "no"})
    assert env["JCODE_NO_TELEMETRY"] == "1"
    assert env["JCODE_CODEMODE"] == "0"
    assert env["https_proxy"] == "http://p"
    assert env["HOME"] == str(tmp_path / "h")
    assert "SECRET_X" not in env
    assert env["DEEPSEEK_API_KEY"] == "k-test"


def test_argv_narrowed_no_forbidden_no_key():
    argv = build_argv("/bin/jcode", provider="deepseek", model=None,
                      prompt="fix it")
    assert "--no-update" in argv
    assert argv[argv.index("--tools") + 1] == ",".join(ALLOWED_TOOLS)
    disabled = argv[argv.index("--disabled-tools") + 1]
    for bad in ("gmail", "browser", "swarm"):
        assert bad in disabled
    # ndjson 默认开（深验 C 片），永不用 --json
    assert argv[-4:] == ["run", "--ndjson", "--", "fix it"]
    assert "--json" not in argv
    assert not any("k-test" in a for a in argv)


def test_space_isolation_and_fail_closed(tmp_path):
    a = space_home(str(tmp_path), "space-a", "emp-1")
    b = space_home(str(tmp_path), "space-b", "emp-1")
    assert a != b
    with pytest.raises(ValueError):
        space_home(str(tmp_path), "", "emp-1")


def test_unavailable_honest_no_fake(tmp_path):
    tool = JcodeCodingTool(binary="/nonexistent/jcode",
                           base_dir=str(tmp_path), space_id="s1")
    assert not tool.available
    with pytest.raises(JcodeUnavailable):
        tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                      api_key="k")


def test_run_task_injected_runner_env_and_residue(tmp_path):
    seen = {}

    def fake_runner(argv, env, cwd, timeout):
        seen.update(argv=argv, env=env, cwd=cwd, timeout=timeout)
        home = Path(env["HOME"])
        (home / "active_pids").write_text("123")
        return SimpleNamespace(stdout="done", stderr="", returncode=0)

    binary = tmp_path / "jcode"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    tool = JcodeCodingTool(binary=str(binary), base_dir=str(tmp_path),
                           space_id="s1", employee_id="e1",
                           runner=fake_runner)
    out = tool.run_task(prompt="fix", workdir=str(tmp_path / "w"),
                        api_key="k-test")
    assert out["success"] and out["telemetry"] == "off"
    assert seen["env"]["JCODE_NO_TELEMETRY"] == "1"
    assert not any("k-test" in a for a in seen["argv"])
    assert not list(Path(seen["env"]["HOME"]).rglob("active_pids"))


def test_tarball_sha256_gate(tmp_path):
    p = tmp_path / "x.tar.gz"
    p.write_bytes(b"nope")
    assert not verify_tarball_sha256(str(p))
    assert len(JCODE_TARBALL_SHA256) == 64
    assert hashlib.sha256(b"nope").hexdigest() != JCODE_TARBALL_SHA256


# --- 深验 A 片（2026-12-24）：超时进程组 / 隔离负例 / argv / json ---


def _fake_binary(tmp_path, body):
    binary = tmp_path / "jcode-fake"
    binary.write_text(f"#!{sys.executable}\n" + body)
    binary.chmod(0o755)
    return str(binary)


def test_timeout_kills_whole_process_group_and_cleans_residue(tmp_path):
    body = (
        "import os, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'])\n"
        "open('pids.txt', 'w').write(f'{os.getpid()} {child.pid}')\n"
        "home = os.environ['HOME']\n"
        "open(os.path.join(home, 'active_pids'), 'w').write('1')\n"
        "open(os.path.join(home, 'streaming_pids'), 'w').write('1')\n"
        "time.sleep(60)\n"
    )
    tool = JcodeCodingTool(binary=_fake_binary(tmp_path, body),
                           base_dir=str(tmp_path), space_id="s1",
                           employee_id="e1", timeout_s=1.0)
    work = tmp_path / "w"
    out = tool.run_task(prompt="x", workdir=str(work), api_key="k")
    assert out["exit_code"] == 124 and not out["success"]
    pids = [int(p) for p in (work / "pids.txt").read_text().split()]
    assert len(pids) == 2
    deadline = time.time() + 5
    alive = list(pids)
    while alive and time.time() < deadline:
        alive = []
        for pid in pids:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                continue
            # zombie 已死但未回收：/proc 状态 Z 不算残留
            try:
                state = Path(f"/proc/{pid}/stat").read_text().rsplit(
                    ")", 1)[1].split()[0]
            except OSError:
                continue
            if state != "Z":
                alive.append(pid)
        if alive:
            time.sleep(0.1)
    assert not alive, f"timeout 后残留进程: {alive}"
    home = space_home(str(tmp_path), "s1", "e1")
    assert not list(home.rglob("active_pids"))
    assert not list(home.rglob("streaming_pids"))


@pytest.mark.parametrize("evil", ["../etc", "/etc/passwd", "a/b", "..",
                                  "x" * 5000, "a\\b", " space "])
def test_space_home_injection_never_escapes_base(tmp_path, evil):
    for space_id, employee_id in ((evil, "e1"), ("s1", evil)):
        home = space_home(str(tmp_path), space_id, employee_id)
        assert home.parent == tmp_path
        assert home.name.startswith("jcode-")


def test_space_home_nul_boundary_no_collision(tmp_path):
    with pytest.raises(ValueError):
        space_home(str(tmp_path), "a\x00b", "c")
    with pytest.raises(ValueError):
        space_home(str(tmp_path), "a", "b\x00c")


def test_same_employee_different_space_different_home(tmp_path):
    homes = {space_home(str(tmp_path), s, "e1")
             for s in ("s1", "s2", "s3")}
    assert len(homes) == 3
    assert space_home(str(tmp_path), "s1", "e1") != space_home(
        str(tmp_path), "s1", "e2")


@pytest.mark.parametrize("prompt", ["serve", "cloud", "login",
                                    "please serve this", "--jarvis",
                                    "--serverless", "--trace"])
def test_prompt_content_never_false_rejected_or_flag_injected(prompt):
    argv = build_argv("/bin/jcode", provider="deepseek", model=None,
                      prompt=prompt)
    # prompt 必须在 -- 分隔符之后作字面 MESSAGE，永不作 flag/子命令
    assert argv[-2:] == ["--", prompt]
    assert argv[-4:-2] == ["run", "--ndjson"]


@pytest.mark.parametrize("bad", ["--tools", "-x", "a b", "a;rm", "",
                                 "a|b", "a$(id)", "x" * 200])
def test_provider_model_injection_rejected(bad):
    with pytest.raises(ValueError):
        build_argv("/bin/jcode", provider=bad, model=None, prompt="x")
    if bad:
        with pytest.raises(ValueError):
            build_argv("/bin/jcode", provider="deepseek", model=bad,
                       prompt="x")


def test_provider_model_legit_values_ok():
    argv = build_argv("/bin/jcode", provider="openai-compatible",
                      model="deepseek/deepseek-chat", prompt="x")
    assert argv[argv.index("--model") + 1] == "deepseek/deepseek-chat"


@pytest.mark.parametrize("var", ["JCODE_NO_TELEMETRY", "HOME", "PATH",
                                 "JCODE_CODEMODE", "x", "A B", "1KEY"])
def test_provider_key_var_cannot_override_reserved_env(tmp_path, var):
    with pytest.raises(ValueError):
        build_env(home=tmp_path / "h", workdir=tmp_path / "w",
                  api_key="k", provider_key_var=var, parent_env={})


def test_json_events_ndjson_default_and_honest_parse(tmp_path):
    # 深验 C 片：ndjson 事件通道优先、默认开；纯文本须显式关
    argv = build_argv("/bin/jcode", provider="deepseek", model=None,
                      prompt="x")
    assert argv[-4:] == ["run", "--ndjson", "--", "x"]
    assert "--ndjson" not in build_argv(
        "/bin/jcode", provider="deepseek", model=None, prompt="x",
        json_events=False)

    def fake_runner(argv, env, cwd, timeout):
        return SimpleNamespace(
            stdout='{"type":"text","delta":"hi"}\nnot json\n'
                   '{"type":"done"}\n',
            stderr="", returncode=0)

    binary = tmp_path / "jcode"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    tool = JcodeCodingTool(binary=str(binary), base_dir=str(tmp_path),
                           space_id="s1", runner=fake_runner)
    out = tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                        api_key="k", json_events=True)
    assert out["events"] == [{"type": "text", "delta": "hi"},
                             {"type": "done"}]
    assert out["unparsed_lines"] == ["not json"]  # 诚实保留，不假造事件
    assert "not json" in out["stdout"]  # 原文保留
    plain = tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                          api_key="k", json_events=False)
    assert "events" not in plain  # 显式关才无事件面
    default = tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                            api_key="k")
    assert default["events"] and default["success"]
    assert default["error"] is None


def test_workdir_root_confinement_blocks_escape(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = root / "link"
    link.symlink_to(outside)
    binary = tmp_path / "jcode"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    tool = JcodeCodingTool(
        binary=str(binary), base_dir=str(tmp_path), space_id="s1",
        workdir_root=str(root),
        runner=lambda argv, **kw: SimpleNamespace(
            stdout="", stderr="", returncode=0))
    with pytest.raises(ValueError):
        tool.run_task(prompt="x", workdir=str(outside), api_key="k")
    with pytest.raises(ValueError):  # symlink 逃逸同样拒
        tool.run_task(prompt="x", workdir=str(link), api_key="k")
    ok = tool.run_task(prompt="x", workdir=str(root / "proj"),
                       api_key="k")
    assert ok["success"]


# --- 深验 C 片（2026-12-25）：清理面 / 成败判定 / ndjson 优先 ---


def _tool_with_runner(tmp_path, runner):
    binary = tmp_path / "jcode"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    return JcodeCodingTool(binary=str(binary), base_dir=str(tmp_path),
                           space_id="s1", employee_id="e1",
                           runner=runner)


def _plant_residue(home):
    """深验实测布局：pid/sessions 为目录，telemetry_id 为文件。"""
    for name in ("active_pids", "streaming_pids", "sessions"):
        (home / name).mkdir(parents=True, exist_ok=True)
        (home / name / "x.json").write_text("{}")
    (home / "telemetry_id").write_text("uuid")
    (home / "session-metadata.db").write_text("db")
    nested = home / ".local" / "share"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "telemetry_id").write_text("uuid2")


def test_401_empty_stdout_judged_by_exit_and_stderr_and_cleaned(tmp_path):
    seen = {}

    def runner(argv, env, cwd, timeout):
        seen["argv"] = argv
        _plant_residue(Path(env["HOME"]))
        # --json 错误面形态：stdout 空、只有 stderr、exit 1
        return SimpleNamespace(
            stdout="", stderr="Error: status 401 Unauthorized",
            returncode=1)

    tool = _tool_with_runner(tmp_path, runner)
    out = tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                        api_key="k")
    assert not out["success"] and out["exit_code"] == 1
    assert "401" in out["error"]  # 错误浮出，不被空 stdout 掩盖
    assert "--ndjson" in seen["argv"] and "--json" not in seen["argv"]
    home = space_home(str(tmp_path), "s1", "e1")
    for name in ("active_pids", "streaming_pids", "sessions",
                 "telemetry_id", "session-metadata.db"):
        assert not list(home.rglob(name)), name


def test_rc0_with_error_event_or_stderr_error_is_failure(tmp_path):
    def runner(argv, env, cwd, timeout):
        return SimpleNamespace(
            stdout='{"type":"start"}\n'
                   '{"type":"error","message":"401 Unauthorized"}\n',
            stderr="Error: 401 Unauthorized", returncode=0)

    out = _tool_with_runner(tmp_path, runner).run_task(
        prompt="x", workdir=str(tmp_path / "w"), api_key="k")
    assert not out["success"] and "401" in out["error"]

    def stderr_only(argv, env, cwd, timeout):
        return SimpleNamespace(
            stdout="", stderr="DEEPSEEK_API_KEY not found",
            returncode=0)

    out2 = _tool_with_runner(tmp_path, stderr_only).run_task(
        prompt="x", workdir=str(tmp_path / "w"), api_key="k",
        json_events=False)
    assert not out2["success"] and "not found" in out2["error"]


def test_runner_exception_still_cleans_residue(tmp_path):
    def runner(argv, env, cwd, timeout):
        _plant_residue(Path(env["HOME"]))
        raise RuntimeError("boom")

    tool = _tool_with_runner(tmp_path, runner)
    with pytest.raises(RuntimeError):
        tool.run_task(prompt="x", workdir=str(tmp_path / "w"),
                      api_key="k")
    home = space_home(str(tmp_path), "s1", "e1")
    assert not list(home.rglob("sessions"))
    assert not list(home.rglob("telemetry_id"))


def test_cleanup_space_removes_whole_home_only(tmp_path):
    tool = _tool_with_runner(
        tmp_path, lambda argv, **kw: SimpleNamespace(
            stdout="", stderr="", returncode=0))
    home = space_home(str(tmp_path), "s1", "e1")
    _plant_residue(home)
    other = space_home(str(tmp_path), "s2", "e1")
    _plant_residue(other)
    assert tool.cleanup_space() is True
    assert not home.exists()
    assert (other / "sessions").is_dir()  # 其他 Space 不受影响
    assert tool.cleanup_space() is False  # 幂等：已无可删


def test_residue_cleanup_never_follows_symlink_out_of_home(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")

    def runner(argv, env, cwd, timeout):
        home = Path(env["HOME"])
        (home / "sessions").symlink_to(outside)
        (home / "telemetry_id").symlink_to(outside / "keep.txt")
        return SimpleNamespace(stdout="", stderr="", returncode=0)

    _tool_with_runner(tmp_path, runner).run_task(
        prompt="x", workdir=str(tmp_path / "w"), api_key="k")
    assert (outside / "keep.txt").read_text() == "keep"


def test_residue_clean_reported_true_when_cleared(tmp_path):
    def runner(argv, env, cwd, timeout):
        _plant_residue(Path(env["HOME"]))
        return SimpleNamespace(stdout="", stderr="", returncode=0)
    out = _tool_with_runner(tmp_path, runner).run_task(
        prompt="x", workdir=str(tmp_path / "w"), api_key="k")
    assert out["residue_clean"] is True
    assert out["residue_remaining"] == []



def test_residue_remaining_reported_when_undeletable(tmp_path, monkeypatch):
    real_unlink = Path.unlink

    def runner(argv, env, cwd, timeout):
        (Path(env["HOME"]) / "telemetry_id").write_text("x")
        return SimpleNamespace(stdout="", stderr="", returncode=0)

    def blocked(self, *a, **kw):
        if self.name == "telemetry_id":
            raise PermissionError("locked")
        return real_unlink(self, *a, **kw)
    monkeypatch.setattr(Path, "unlink", blocked)
    out = _tool_with_runner(tmp_path, runner).run_task(
        prompt="x", workdir=str(tmp_path / "w"), api_key="k")
    assert out["residue_clean"] is False
    assert out["residue_remaining"] == ["telemetry_id"]
