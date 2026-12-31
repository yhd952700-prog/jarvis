"""Every pwsh step must fail on a native command failure.

The runner injects ``$ErrorActionPreference = 'stop'`` for pwsh, which
only stops on cmdlet errors.  A native command (go test, choco,
python, uv, node) exiting non-zero mid-script is silently masked
whenever a later command succeeds, because
``$PSNativeCommandUseErrorActionPreference`` defaults to false:
``go vet``/``go test`` could fail and the step still went green on
the strength of ``go build`` + the hello smoke.  Every pwsh step
must therefore opt into native-error preference as its first
statement, or check ``$LASTEXITCODE`` itself (the install-lifecycle
step, which dumps logs before throwing, and the choco step, which
must also accept reboot-required codes 1641/3010).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
STRICT = "$PSNativeCommandUseErrorActionPreference = $true"


def _pwsh_steps():
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        lines = wf.read_text().splitlines()
        for i, line in enumerate(lines):
            if line.strip() != "shell: pwsh":
                continue
            indent = len(line) - len(line.lstrip())
            name = "?"
            for back in range(i - 1, max(i - 6, -1), -1):
                m = re.match(r"\s*-?\s*name:\s*(.+)", lines[back])
                if m:
                    name = m.group(1).strip()
                    break
            run = None
            for j in range(i + 1, min(i + 8, len(lines))):
                m = re.match(r"(\s*)run:\s*(.*)$", lines[j])
                if not m:
                    continue
                if m.group(2).strip() in ("|", "|-", ">", ">-"):
                    block = []
                    for k in range(j + 1, len(lines)):
                        nxt = lines[k]
                        if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                            break
                        block.append(nxt.strip())
                    run = block
                else:
                    run = [m.group(2).strip()]
                break
            yield wf.name, name, run


def test_pwsh_steps_fail_on_native_errors():
    bad = []
    seen = 0
    for wf, name, run in _pwsh_steps():
        seen += 1
        if run is None:
            bad.append(f"{wf}: {name}: pwsh step without run block found")
            continue
        body = [ln for ln in run if ln and not ln.startswith("#")]
        if body and body[0].startswith(STRICT):
            continue
        if any("$LASTEXITCODE" in ln for ln in body):
            continue
        bad.append(f"{wf}: {name}: native failure can be masked")
    assert seen, "no pwsh steps found"
    assert not bad, "\n".join(bad)
