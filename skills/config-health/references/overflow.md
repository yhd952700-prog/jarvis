# config-health (continued)

## Env Inputs

Findings are a function of the settings files and these variables, not of the
process environment:

| Variable | Effect |
|----------|--------|
| `CONFIG_HEALTH_USER_HOME` | user home; also what `~` and `$HOME` resolve to |
| `CLAUDE_CONFIG_DIR` | Claude data root; user settings and the rule-health log; default `~/.jarvis` |
| `CLAUDE_PROJECT_DIR` | project dir |
| `CONFIG_HEALTH_PLUGIN_ROOT` | pins the plugin root |
| `CLAUDE_PLUGIN_ROOT` | plugin root; `CONFIG_HEALTH_PLUGIN_ROOT` wins |

When a launcher sets `CLAUDE_CONFIG_DIR`, `~/.jarvis/settings.json` is not the
file Claude loads. The monitor reads `$CLAUDE_CONFIG_DIR/settings.json` instead,
and `--check` prints the root it resolved.

**More than one plugin installed?** The provider sets `CLAUDE_PLUGIN_ROOT` to
the root of the plugin that is *running*, so a settings line wired for a second
plugin is judged against the wrong directory. One variable cannot describe two
plugins; set `CONFIG_HEALTH_PLUGIN_ROOT` explicitly in that case.

**Standalone install?** Copy the entry point **and its three helper modules**
(`config_health_constants.py`, `config_health_paths.py`, `config_health_scan.py`)
into the same directory as `config-health.py`; the entry imports them by name.
That puts it where no plugin root is in its environment. Two things follow, and
both are worth acting on rather than ignoring:

- `${CLAUDE_PLUGIN_ROOT}/…` lines become unresolvable, so they are skipped —
  silence, not verification;
- the plugin root is no longer one of the directories a relative path is checked
  against, so **ECC's own `scripts/hooks/x.js` references get judged against
  your project and your home, and this repo's 23 hooks produce 17 findings.**
  Those findings are not noise; they are the monitor correctly reporting that
  it cannot see the plugin.

Set `CONFIG_HEALTH_PLUGIN_ROOT` in the hook's `env` block, or wire those hooks
with `~` or `$HOME`, if you want them covered.

## PreToolUse Cost (opt-in)

`--pretool` is opt-in. If you wire it, it runs once per matched tool call —
typically every Edit and every Write — in a fresh process, and the audit runs on
every one of them. "Does this script exist" is a property of the settings files,
not of the call about to run, so a per-tool hook adds no tool-specific evidence.

Measured on this repository's **real 23 hook commands**, Python 3.12 on
Windows, interleaved A/B so scheduler drift cancels, median of 30 paired runs:

| | before | after |
|---|---|---|
| the wiring audit itself, in process | 4.33 ms | **3.83 ms** |
| parsing and compiling this script (a `__main__` script is never byte-cached) | 1.06 ms | 3.00 ms |
| whole `--pretool` process, median | 50.6 ms | 54.7 ms |
| `python -c pass`, for reference | 42.1 ms | 42.1 ms |

Two things worth separating, because they point in opposite directions:

- **The audit got cheaper.** 4.33 ms → 3.83 ms, despite now doing strictly more
  work: expanding placeholders, splitting commands like a shell, and checking
  three roots per relative path. The old version spent that time producing 55
  findings about files that exist, each one a `stat` plus a formatted string.
- **The script got bigger, and that is the whole cost.** 10.7 KB → 42 KB is
  +1.9 ms of parse-and-compile on every invocation, because a script run as
  `__main__` is never byte-cached to a `.pyc`.

Net: **+4.1 ms on a ~55 ms hook invocation, about 8%**, and the honest
attribution is script size, not the audit. Stripping every docstring recovers
0.15 ms of the compile, so it is the code, not the prose.

This is why the default wiring keeps only `--startup`: the audit runs once per
session instead of once per matched tool call, and the parse cost goes with it.
Opt in only if the per-call check is worth about 8% on each matched call.

The hook payload is drained and discarded, never parsed and never printed. Its
size cannot change the verdict. `timeout` in the hook wiring, not the read, is
what bounds a hanging hook.

## Examples

Missing hook script:
`hook "PreToolUse" references missing script: .claude/scripts/ghost.py` → the
settings file points at a file that is not there. Still exit 0.

Dead rule reference:
`CLAUDE.md references missing rule file: rules/ghost.md` → exit 0.

Rule staleness:
`rule "双池强制触发" has not fired in the last 5 sessions → may be dead` — the
window is the five most recent complex sessions, not an arbitrary number of
sessions back. Any positive count inside that window keeps the rule alive, even
in a short session: a count above zero means the rule did fire.

Healthy plugin install:
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hooks/guard.py"` with the plugin
installed → no finding. If `guard.py` is genuinely absent from the plugin →
one finding, still exit 0 — **provided `CLAUDE_PLUGIN_ROOT` (or
`CONFIG_HEALTH_PLUGIN_ROOT`) is set in the monitor's own environment.** Without
it the token is unresolvable and there is no finding either way.

What this monitor reads: the hook-wired settings files — `settings.json` in the
user dir, in the project dir, and `.claude/settings.local.json` in the project
dir; plus the plugin's own `hooks/hooks.json` when `CLAUDE_PLUGIN_ROOT` (or
`CONFIG_HEALTH_PLUGIN_ROOT`) is set — `CLAUDE.md` (in the project dir), and
`$CLAUDE_CONFIG_DIR/session-data/rule-health.jsonl` (default
`~/.jarvis/session-data/rule-health.jsonl`). It reads no documentation to find
references, and it does not count how many places a script is wired.

## Install

**ECC users:** install the `config-health` module with an explicit hook decision — the ECC installer at an exact reviewed version pin (never an unpinned package-runner fetch) with `--modules config-health --enable-hooks` for the default SessionStart wiring, or the `full` profile with hook consent. The installer refuses to apply a hook-shipping module without `--enable-hooks` or `--no-hooks`. It is a **Claude-only** module; PreToolUse is opt-in. It does not target other harnesses, so it stays isolated from shared 13-harness modules.

The module ships its own hook config (`manifests/install-assets/config-health-hooks.json`), merged into `settings.json` at install time with the install root substituted for `${CLAUDE_PLUGIN_ROOT}` — so a home install points at `~/.jarvis/scripts/config-health.py` and a project install at `<project>/.claude/scripts/config-health.py`. Because that merge is a settings write, it is gated by hook consent:

- Installer `--modules config-health --enable-hooks` (exact reviewed version pin only) wires the SessionStart hook.
- Installer `--modules config-health --no-hooks` (exact reviewed version pin only) installs the script and skill only; nothing is written to `settings.json`, and you wire it yourself from the JSON below.

Uninstall removes the hook entry along with the files.

**Standalone:** copy `scripts/config-health.py` and the three helper modules
(`config_health_constants.py`, `config_health_paths.py`, `config_health_scan.py`)
to `${CLAUDE_CONFIG_DIR:-~/.jarvis}/scripts/` and verify the entry point exists
before enabling. The helpers must sit in the same directory as the entry point.
If your launcher sets `CLAUDE_CONFIG_DIR`, use that path in the hook command;
`~/.jarvis` is not the file Claude loads in that setup.

**Important:** Merge these hook entries into your existing `hooks` object — do not replace it, or you will lose hooks like delivery-gate.

Default (SessionStart only):

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "python3 ~/.jarvis/scripts/config-health.py --startup", "timeout": 60}]}]
  }
}
```

Optional per-tool mode (opt-in; adds a fresh process on every matched Edit and
Write; not recommended by default):

```json
{
  "hooks": {
    "PreToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "python3 ~/.jarvis/scripts/config-health.py --pretool", "timeout": 60}]}]
  }
}
```

## Design Principles

1. Never block on process monitoring — config-health warns; delivery-gate blocks
2. Check what delivery-gate can't — config behavior vs filesystem state
3. Bias every judgement toward silence, and count what you did not judge. A
   path this monitor cannot build is unknown, not missing. A relative path is
   reported only when it is missing under every audited root. The asymmetry is
   deliberate: silence costs a missed check, a false warning costs the user's
   trust in every other line this hook prints.
4. Say what you did not check. `--check` prints the skipped, unparsed and
   cross-root counts, so a blind spot can be found and fixed rather than
   assumed.

## Files

| File | Purpose | Hook |
|------|---------|------|
| scripts/config-health.py | CLI entry: startup, pre-tool, check | SessionStart; PreToolUse opt-in |
| scripts/config_health_constants.py | Constants, regexes, audit sets | — |
| scripts/config_health_paths.py | Path resolution and defensive reads | — |
| scripts/config_health_scan.py | Shell-command tokenising and scanning | — |
