"""Batch 30 whole-official POC: assistant-ui + anarlog.

assistant-ui @assistant-ui/react 0.16.4 (assistant-ui/
assistant-ui, MIT verbatim npm tarball LICENSE Copyright
(c) 2026 AgentbaseAI Inc.; sha512 integrity pinned below,
Assistant Cloud optional hosted persistence not taken):
official useLocalRuntime with a local ChatModelAdapter,
AssistantRuntimeProvider, ThreadPrimitive / MessagePrimitive
/ ComposerPrimitive rendered whole in jsdom, initial
messages, runtime append driving the adapter run, and
ExportedMessageRepository roundtrip. Division: locked
workbench stays sole shipped UI authority and
chat_value.judged_message_branch stays sole shipped
message-branch judgement -- queue class-2 pinned preset
only, no frontend dependency, src zero assistant-ui import.

anarlog desktop_v2.0.22 (fastrepl/anarlog, MIT verbatim
LICENSE Copyright (c) 2023-present Fastrepl, Inc. for the
community layer; LICENSING.md path boundary read first --
enterprise/** is commercially licensed and never taken,
bundled or run): official linux x86_64 .deb sha256 pinned
below, bundled anarlog-cli run whole (version, help,
auth status, meetings capabilities, doctor on an empty
base fail-closed, MCP initialize + tools/list over stdio).
Division: note_value.judged_meeting_capture stays sole
shipped meeting-capture judgement and Jarvis notes stay
the shipped notes authority -- queue class-2 pinned preset
only, no second meeting/notes authority, real capture /
transcription / Hughes meetings NOT_VERIFIED.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PINS = ["@assistant-ui/react@0.16.4", "react@18.3.1",
        "react-dom@18.3.1", "jsdom@31.3.0"]
INTEGRITY = {
    "node_modules/@assistant-ui/react":
        "sha512-SVSxeQgCNIhORbfG/2ukFlEvGwxeWaYftwJEsBu6leBBEjUflLGLzl2Ny1v6eQc9pVYIY+w237+Yc1CmE+m3/Q==",
    "node_modules/react":
        "sha512-wS+hAgJShR0KhEvPJArfuPVN1+Hz1t0Y6n5jLrGQbkb4urgPE/0Rve+1kMB1v/oWgHgm4WIcV+i7F2pTVj+2iQ==",
    "node_modules/react-dom":
        "sha512-5m4nQKp+rZRb09LNH59GM4BxTh9251/ylbKIbpe7TpGxfJ+9kv6BLkLBXIjjspbgbnIBNqlI23tRnTWT0snUIw==",
    "node_modules/jsdom":
        "sha512-hyf2HAV7ephSEDFJmJDEgNqPb303dTULcAgSJWnbNMzSd1Rcaj/CNZ6NUKnA3b59WvlMnq4jufTJ1x9TNY1fmQ==",
}
ANARLOG_VERSION = "2.0.22"
ANARLOG_DEB_URL = (
    "https://github.com/fastrepl/anarlog/releases/download/"
    "desktop_v2.0.22/anarlog-linux-x86_64.deb")
ANARLOG_DEB_SHA256 = (
    "3ee7dff655e8bfa3f5dc74b0e7e23c71ebfbf1172de13c79116e33f972591e2b")

FIXTURE = r"""
import { JSDOM } from 'jsdom';
const dom = new JSDOM('<!doctype html><html><body>' +
  '<div id="root"></div></body></html>',
  { url: 'http://localhost/' });
for (const [key, value] of Object.entries({
  window: dom.window, document: dom.window.document,
  navigator: dom.window.navigator,
  HTMLElement: dom.window.HTMLElement,
  Element: dom.window.Element, Node: dom.window.Node,
  getComputedStyle: dom.window.getComputedStyle,
  MutationObserver: dom.window.MutationObserver,
  ResizeObserver: dom.window.ResizeObserver ||
    class { observe() {} unobserve() {} disconnect() {} },
  IntersectionObserver: dom.window.IntersectionObserver ||
    class { observe() {} unobserve() {} disconnect() {} },
})) {
  Object.defineProperty(globalThis, key,
    { value, configurable: true, writable: true });
}
globalThis.requestAnimationFrame = (cb) => setTimeout(cb, 0);
globalThis.cancelAnimationFrame = (id) => clearTimeout(id);
globalThis.IS_REACT_ACT_ENVIRONMENT = true;
if (!dom.window.HTMLElement.prototype.scrollIntoView) {
  dom.window.HTMLElement.prototype.scrollIntoView = () => {};
}
const assert = (cond, msg) => {
  if (!cond) throw new Error('ASSERT ' + msg);
};
const React = (await import('react')).default;
const { act } = React;
const { createRoot } = await import('react-dom/client');
const A = await import('@assistant-ui/react');
for (const name of ['useLocalRuntime',
    'AssistantRuntimeProvider', 'ThreadPrimitive',
    'MessagePrimitive', 'ComposerPrimitive',
    'ExportedMessageRepository', 'fromThreadMessageLike']) {
  assert(A[name], 'missing export ' + name);
}
let runs = 0;
const adapter = {
  async *run({ messages }) {
    runs += 1;
    const last = messages[messages.length - 1];
    assert(last.role === 'user', 'adapter last role');
    yield { content: [{ type: 'text',
      text: 'adapter-reply' }] };
  },
};
let captured = null;
const Message = () => React.createElement(
  A.MessagePrimitive.Root, null,
  React.createElement(A.MessagePrimitive.Parts));
function App() {
  const runtime = A.useLocalRuntime(adapter, {
    initialMessages: [
      { role: 'user', content: 'ping' },
      { role: 'assistant', content: 'pong' },
    ],
  });
  captured = runtime;
  return React.createElement(A.AssistantRuntimeProvider,
    { runtime },
    React.createElement(A.ThreadPrimitive.Root, null,
      React.createElement(A.ThreadPrimitive.Viewport, null,
        React.createElement(A.ThreadPrimitive.Messages,
          { components: { Message } })),
      React.createElement(A.ComposerPrimitive.Root, null,
        React.createElement(A.ComposerPrimitive.Input,
          { placeholder: 'type here' }),
        React.createElement(A.ComposerPrimitive.Send, null,
          'Send'))));
}
const root = createRoot(document.getElementById('root'));
await act(async () => { root.render(React.createElement(App)); });
let text = document.body.textContent;
assert(text.includes('ping'), 'initial user rendered: ' + text);
assert(text.includes('pong'), 'initial assistant rendered');
assert(document.querySelector('textarea'), 'composer input');
assert(captured, 'runtime captured');
await act(async () => {
  captured.thread.append({ role: 'user',
    content: [{ type: 'text', text: 'again' }] });
  await new Promise((r) => setTimeout(r, 200));
});
text = document.body.textContent;
assert(runs === 1, 'adapter runs ' + runs);
assert(text.includes('again'), 'appended user rendered');
assert(text.includes('adapter-reply'),
  'adapter reply rendered: ' + text);
const state = captured.thread.getState();
assert(state.messages.length === 4,
  'messages ' + state.messages.length);
const exported = A.ExportedMessageRepository.fromArray(
  state.messages);
assert(exported.messages.length === 4,
  'exported ' + exported.messages.length);
const restored = A.ExportedMessageRepository
  .fromBranchableArray(exported.messages,
    { headId: exported.messages[3].message.id });
assert(restored.messages.length === 4,
  'restored roundtrip');
assert(restored.messages[3].message.role === 'assistant',
  'restored tail role');
await act(async () => { root.unmount(); });
console.log('assistant-ui messages=4 runs=1 ' +
  'composer=ok export=4 roundtrip=ok');
console.log('PASS assistant-ui whole official local ' +
  'runtime + primitives usage');
"""


def run(args, **kw):
    kw.setdefault("timeout", 900)
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=kw.pop("timeout"), **kw)


def assistant_ui_part(tmp: Path) -> int:
    inst = run(["npm", "install", "--prefix", str(tmp),
                "--no-audit", "--no-fund", "--ignore-scripts",
                *PINS])
    print(inst.stdout[-1000:])
    assert inst.returncode == 0, inst.stderr[-2000:]
    lock = json.loads(
        (tmp / "package-lock.json").read_text(encoding="utf-8"))
    for key, integrity in INTEGRITY.items():
        got = lock["packages"][key].get("integrity")
        assert got == integrity, (key, got)
    lic = (tmp / "node_modules/@assistant-ui/react/LICENSE"
           ).read_text(encoding="utf-8")
    assert "MIT License" in lic
    assert "Copyright (c) 2026 AgentbaseAI Inc." in lic
    print("integrity pins ok:", len(INTEGRITY), "packages")
    fixture = tmp / "chat.mjs"
    fixture.write_text(FIXTURE, encoding="utf-8")
    ran = run(["node", str(fixture)], cwd=tmp)
    print(ran.stdout)
    assert ran.returncode == 0, ran.stderr[-3000:]
    assert "assistant-ui messages=4 runs=1" in ran.stdout
    return 4


def anarlog_part(tmp: Path) -> int:
    tmp.mkdir(parents=True, exist_ok=True)
    deb = tmp / "anarlog.deb"
    print("downloading", ANARLOG_DEB_URL)
    with urllib.request.urlopen(ANARLOG_DEB_URL,
                                timeout=600) as resp, \
            open(deb, "wb") as fh:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
    h = hashlib.sha256()
    with open(deb, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == ANARLOG_DEB_SHA256, digest
    print("anarlog deb sha256 ok", deb.stat().st_size)
    dest = tmp / "anarlog-dist"
    dest.mkdir()
    ext = run(["dpkg-deb", "-x", str(deb), str(dest)])
    assert ext.returncode == 0, ext.stderr[-2000:]
    named = [p for p in dest.rglob("*") if p.is_file()
             and "anarlog" in p.name.lower()]
    for p in named:
        print("anarlog file", p.relative_to(dest),
              p.stat().st_size)
    assert named, "no anarlog files in deb"
    env = dict(os.environ, HOME=str(tmp / "home"))
    (tmp / "home").mkdir(exist_ok=True)
    # usr/bin/anarlog is the GPUI desktop binary (needs GUI
    # libs); the bundled CLI is a separate executable.
    # Prefer cli-named files, probe each with --version.
    ordered = sorted(
        named, key=lambda p: ("cli" not in p.name.lower(),
                              p.stat().st_size))
    cli = None
    ver = None
    for cand in ordered:
        cand.chmod(0o755)
        probe = run([str(cand), "--version"], env=env,
                    timeout=60)
        print("probe", cand.relative_to(dest),
              probe.returncode, probe.stdout.strip()[:120],
              probe.stderr.strip()[:200])
        if ANARLOG_VERSION in probe.stdout:
            cli, ver = cand, probe
            break
    assert cli is not None, "no anarlog CLI answered version"
    print("anarlog cli", cli.relative_to(dest))

    def cli_run(*args, **kw):
        return run([str(cli), *args], env=env, **kw)
    help_out = cli_run("--help")
    assert help_out.returncode == 0, help_out.stderr
    for word in ("meetings", "doctor", "mcp"):
        assert word in help_out.stdout, help_out.stdout
    auth = cli_run("auth", "status")
    print("auth:", auth.stdout.strip(), auth.returncode)
    assert auth.returncode == 0, auth.stderr
    caps = cli_run("meetings", "capabilities")
    print("capabilities:", caps.stdout.strip()[:500])
    assert caps.returncode == 0, caps.stderr
    base = tmp / "base"
    doctor = cli_run("--base", str(base), "--json", "doctor")
    print("doctor rc", doctor.returncode,
          doctor.stdout.strip()[:500])
    assert doctor.returncode != 0, "doctor must fail closed"
    payload = json.loads(doctor.stdout)
    flat = json.dumps(payload).lower()
    assert "false" in flat or "no" in flat, payload
    # MCP needs a local database file: empty sqlite fixture
    # (no meetings, no account, no port) is enough for the
    # official server to answer initialize + tools/list.
    import sqlite3
    base.mkdir(parents=True, exist_ok=True)
    sqlite3.connect(base / "app.db").close()
    # MCP over stdio: initialize + tools/list, no account/port.
    requests = "\n".join([
        json.dumps({"jsonrpc": "2.0", "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "jarvis-poc",
                                       "version": "0"}}}),
        json.dumps({"jsonrpc": "2.0",
                    "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2,
                    "method": "tools/list", "params": {}}),
    ]) + "\n"
    mcp = run([str(cli), "--base", str(base), "mcp"],
              input=requests, env=env, timeout=120)
    print("mcp stdout:", mcp.stdout[:2000])
    print("mcp stderr:", mcp.stderr[:1000])
    tools = []
    for line in mcp.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        msg = json.loads(line)
        if msg.get("id") == 2:
            tools = [t["name"] for t in
                     msg["result"]["tools"]]
    assert "list_meetings" in tools, tools
    assert "get_meeting" in tools, tools
    print(f"anarlog version={ANARLOG_VERSION} "
          f"tools={len(tools)} doctor=fail-closed")
    return len(tools)


def main() -> int:
    from src.common.assistant_ui_status import (
        assistant_ui_status)
    from src.common.anarlog_status import anarlog_status
    from src.common.chat_value import judged_message_branch
    from src.common.note_value import judged_meeting_capture

    aui = assistant_ui_status()
    assert aui["provider"] == "assistant-ui"
    assert aui["licence"] == "MIT"
    assert aui["pinned_version"] == "0.16.4"
    assert aui["bundled"] is False
    assert aui["runs_code"] is False
    assert aui["approval_required"] is True
    verdict = judged_message_branch(
        "edit", role="user", message_id="m1", parent_id="m1",
        preserve_original=True, run_in_progress=False,
        branch_count=1)
    assert verdict == "fork_branch", verdict
    rewrite = judged_message_branch(
        "edit", role="user", message_id="m1", parent_id="m1",
        preserve_original=False, run_in_progress=False,
        branch_count=1)
    assert rewrite == "refuse_in_place_history_rewrite"

    ana = anarlog_status()
    assert ana["provider"] == "anarlog"
    assert "MIT" in ana["licence"]
    assert "enterprise" in ana["licence"]
    assert ana["pinned_version"] == ANARLOG_VERSION
    assert ana["bundled"] is False
    assert ana["runs_code"] is False
    assert ana["approval_required"] is True
    capture = judged_meeting_capture(
        "device_audio", True, "local", "local", "local")
    assert capture == "capture_local_private", capture
    bot = judged_meeting_capture(
        "bot_join", True, "local", "local", "local")
    assert bot == "refuse_bot_join", bot

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        messages = assistant_ui_part(tmp / "aui")
        tools = anarlog_part(tmp / "ana")
    print(f"ASSISTANT_UI_ANARLOG_POC assistant-ui=0.16.4 "
          f"messages={messages} composer=ok export=4 "
          f"anarlog={ANARLOG_VERSION} mcp_tools={tools} "
          f"doctor=fail-closed integrity=4 "
          f"deb_sha256={ANARLOG_DEB_SHA256[:12]}")
    print("PASS assistant-ui official usage (pinned preset, "
          "workbench stays UI authority)")
    print("PASS anarlog official CLI/MCP usage (pinned "
          "preset, note_value stays capture judgement, "
          "enterprise excluded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
