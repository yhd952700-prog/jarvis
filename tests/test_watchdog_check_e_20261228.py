"""watchdog-check-e: shell watchdog + MemoryWatchdog residual shapes.

Probe-proven (temp dir): tampered gw-<port>.miss content was fed to
bash arithmetic -- ``port[$(cmd)]`` executed the command, garbage
crashed probe_miss (defer forever), negative/octal/expression values
rode; garbage ports traversed sample/miss paths; garbage/negative
RSS_LIMIT_KB silently disabled or churned proactive replacement;
zombie stat Zs/Z+ read not-gone (replacement never proceeds);
tampered sample peak (string/list/Infinity/huge) froze or poisoned
the sample, garbage pid/rss crashed the write, sample symlink was
written through; MemoryWatchdog marker symlink written through,
JARVIS_DATA_DIR unjudged, status enabled hardcoded True.
"""
import json
import os
import subprocess
import textwrap

SCRIPT = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "scripts", "run_watchdog.sh"))


def _bash(driver, tmp_path, extra_env=None):
    env = {**os.environ,
           "JARVIS_DATA_ROOT": str(tmp_path),
           "JARVIS_HOME": str(tmp_path),
           "JARVIS_VENV": "python3",
           "WATCHDOG_LOG": str(tmp_path / "watchdog.log"),
           **(extra_env or {})}
    return subprocess.run(["bash", "-c", driver], env=env,
                          capture_output=True, text=True, timeout=60)


def test_probe_miss_tampered_content_never_executes_or_defers(tmp_path):
    pwned = tmp_path / "PWNED"
    driver = textwrap.dedent(f"""
        set -u
        source "{SCRIPT}"
        printf 'port[$(touch {pwned})]' > "{tmp_path}/gw-8991.miss"
        echo "inject=$(probe_miss 8991)"
        printf 'abc' > "{tmp_path}/gw-8991.miss"; echo "garbage=$(probe_miss 8991)"
        printf -- '-100' > "{tmp_path}/gw-8991.miss"; echo "neg=$(probe_miss 8991)"
        printf '1+999' > "{tmp_path}/gw-8991.miss"; echo "expr=$(probe_miss 8991)"
        printf '08' > "{tmp_path}/gw-8991.miss"; echo "octal=$(probe_miss 8991)"
        printf '1' > "{tmp_path}/gw-8991.miss"; echo "second=$(probe_miss 8991)"
        ln -sf "{tmp_path}/victim" "{tmp_path}/gw-8992.miss"
        echo VICTIM > "{tmp_path}/victim"
        echo "link=$(probe_miss 8992) victim=$(cat {tmp_path}/victim)"
        probe_miss '../evil' && echo "traversal=accepted" || echo "traversal=refused"
    """)
    proc = _bash(driver, tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert not pwned.exists(), proc.stdout
    for line in ("inject=1", "garbage=1", "neg=1", "expr=1",
                 "octal=9", "second=2", "link=1 victim=VICTIM",
                 "traversal=refused"):
        assert line in proc.stdout, proc.stdout
    assert not (tmp_path.parent / "evil.miss").exists()


def test_ports_and_rss_limit_judged(tmp_path):
    driver = textwrap.dedent(f"""
        set -u
        source "{SCRIPT}"
        echo "rss=$RSS_LIMIT_KB"
        record_gw_sample '../../evil' 111 200 5000 && echo "sample=accepted" || echo "sample=refused"
        start_gw 'abc' "{tmp_path}/data" && echo "start=accepted" || echo "start=refused"
        ready '99999' && echo "ready=accepted" || echo "ready=refused"
        echo "listener=[$(port_listener_pid '8991;id')]"
    """)
    for bad in ("abc", "-5", "0", "1.5", "99999999999999999999"):
        proc = _bash(driver, tmp_path, {"RSS_LIMIT_KB": bad})
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "rss=1258291" in proc.stdout, (bad, proc.stdout)
        assert "sample=refused" in proc.stdout
        assert "start=refused" in proc.stdout
        assert "ready=refused" in proc.stdout
        assert "listener=[]" in proc.stdout
    proc = _bash(driver, tmp_path, {"RSS_LIMIT_KB": "1"})
    assert "rss=1" in proc.stdout, proc.stdout  # test contract stays
    assert not (tmp_path.parent / "evil.sample").exists()


def test_main_skips_invalid_and_duplicate_ports(tmp_path):
    driver = textwrap.dedent(f"""
        set -u
        export JARVIS_GATEWAY_PORTS="abc 0 99999 ../evil"
        source "{SCRIPT}"
        main
        echo "main_rc=$?"
        ls "{tmp_path}"
    """)
    proc = _bash(driver, tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "main_rc=0" in proc.stdout
    assert "gw-abc" not in proc.stdout
    assert "heartbeat ports=" in (tmp_path / "watchdog.log").read_text()


def test_old_gone_zombie_variants(tmp_path):
    driver = textwrap.dedent(f"""
        set -u
        source "{SCRIPT}"
        kill(){{ return 0; }}
        ps(){{ echo "Zs"; }}; old_gone 4242 && echo "Zs=gone" || echo "Zs=alive"
        ps(){{ echo "Z+"; }}; old_gone 4242 && echo "Zp=gone" || echo "Zp=alive"
        ps(){{ echo "Ss"; }}; old_gone 4242 && echo "Ss=gone" || echo "Ss=alive"
    """)
    proc = _bash(driver, tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for line in ("Zs=gone", "Zp=gone", "Ss=alive"):
        assert line in proc.stdout, proc.stdout


def test_sample_tamper_judged_and_symlink_not_followed(tmp_path):
    sample = tmp_path / "gw-8991.sample"
    driver = textwrap.dedent(f"""
        set -u
        source "{SCRIPT}"
        record_gw_sample 8991 111 200 5000
        record_gw_sample 8991 notapid 200 notanum
        record_gw_sample 8991 222 200 3000
    """)
    for tampered in ('{"peak_rss_kb": "999999999"}', "[1,2]",
                     '{"peak_rss_kb": 1e999}',
                     '{"peak_rss_kb": 999999999999}'):
        sample.write_text(tampered, encoding="utf-8")
        proc = _bash(driver, tmp_path)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        data = json.loads(sample.read_text(encoding="utf-8"))
        assert data["pid"] == 222 and data["rss_kb"] == 3000, data
        assert data["peak_rss_kb"] == 5000, data
    victim = tmp_path / "victim.txt"
    victim.write_text("VICTIM", encoding="utf-8")
    link = tmp_path / "gw-8992.sample"
    link.symlink_to(victim)
    proc = _bash(f'source "{SCRIPT}"; record_gw_sample 8992 111 200 5000',
                 tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert victim.read_text(encoding="utf-8") == "VICTIM"
    assert not link.is_symlink()
    assert json.loads(link.read_text())["peak_rss_kb"] == 5000


def test_memory_watchdog_marker_and_status(monkeypatch, tmp_path):
    from src.gateway import memory_watchdog as mw

    monkeypatch.setenv("JARVIS_MEMORY_WATCHDOG", "0")
    assert mw.MemoryWatchdog(rss_fn=lambda: 0).status()["enabled"] is False
    monkeypatch.setenv("JARVIS_MEMORY_WATCHDOG", "1")
    assert mw.MemoryWatchdog(rss_fn=lambda: 0).status()["enabled"] is True

    victim = tmp_path / "victim.txt"
    victim.write_text("VICTIM", encoding="utf-8")
    link = tmp_path / "marker.json"
    link.symlink_to(victim)
    killed = []
    monkeypatch.setattr(mw.os, "kill",
                        lambda pid, sig: killed.append(sig))
    w = mw.MemoryWatchdog(marker_path=str(link))
    w._default_restart(2 * 1024 ** 3)
    assert victim.read_text(encoding="utf-8") == "VICTIM"
    assert not link.is_symlink()
    assert json.loads(link.read_text())["reason"] == \
        "memory_watchdog_restart"
    assert killed

    # Tampered marker path after construction is re-judged; secret
    # data-dir env falls back instead of riding into the marker path.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("JARVIS_DATA_DIR", "api_key=sk-secretvalue123456")
    w2 = mw.MemoryWatchdog()
    w2._marker_path = "CON/marker.json"
    w2._default_restart(2 * 1024 ** 3)
    fallback = tmp_path / "data" / "memory_watchdog_restart.json"
    assert fallback.exists()
    assert not (tmp_path / "CON").exists()
