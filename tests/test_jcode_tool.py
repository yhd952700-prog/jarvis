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
    assert argv[-3:] == ["run", "--", "fix it"]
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
    assert argv[-3] == "run"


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


def test_json_events_opt_in_ndjson_and_honest_parse(tmp_path):
    argv = build_argv("/bin/jcode", provider="deepseek", model=None,
                      prompt="x", json_events=True)
    assert argv[-4:] == ["run", "--ndjson", "--", "x"]
    assert "--ndjson" not in build_argv(
        "/bin/jcode", provider="deepseek", model=None, prompt="x")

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
                          api_key="k")
    assert "events" not in plain  # 默认关，行为不变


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
