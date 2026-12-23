"""jcode 集成负测：隔离/遥测关/工具名单/Key 不落 argv/不在位 fail-closed。"""
import hashlib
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
    assert argv[-2:] == ["run", "fix it"]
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
