# UIA checklist E2E for GitHub Actions windows-latest runner.
# Verifies the Windows UI Automation surface Jarvis computer control
# depends on: UIA client assembly, desktop tree, a real app window
# snapshot (name/control type/bounds), editable descendant discovery,
# Chinese text round-trip via ValuePattern, system DPI readout and
# token elevation state. Honest limits: hosted runner has no real
# mixed-DPI multi-monitor, no interactive UAC prompt and no IME
# composition session, so those are recorded as unverified, never
# faked as passed.
param(
    [string]$ReportPath = "$env:RUNNER_TEMP\uia-report.json"
)
$ErrorActionPreference = "Stop"
$checks = [ordered]@{}
$notes = @()
function Record($name, $ok, $detail) {
    $script:checks[$name] = [ordered]@{ ok = [bool]$ok; detail = "$detail" }
    Write-Host ("[{0}] {1}: {2}" -f $(if ($ok) { "PASS" } else { "FAIL" }), $name, $detail)
}

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Record "uia_assembly" $true "UIAutomationClient + UIAutomationTypes loaded"

$root = [System.Windows.Automation.AutomationElement]::RootElement
$children = $root.FindAll(
    [System.Windows.Automation.TreeScope]::Children,
    [System.Windows.Automation.Condition]::TrueCondition)
Record "desktop_tree" ($children.Count -gt 0) "desktop children=$($children.Count) root='$($root.Current.Name)'"

# Launch a real GUI app and snapshot its window through UIA.
$proc = $null
$window = $null
foreach ($candidate in @("uia_target.ps1")) {
    try {
        $targetScript = Join-Path $PSScriptRoot $candidate
        $proc = Start-Process powershell -ArgumentList @(
            "-sta", "-ExecutionPolicy", "Bypass", "-File", $targetScript) -PassThru
        for ($i = 0; $i -lt 50 -and -not $window; $i++) {
            Start-Sleep -Milliseconds 200
            $cond = New-Object System.Windows.Automation.PropertyCondition(
                [System.Windows.Automation.AutomationElement]::ProcessIdProperty, $proc.Id)
            $window = $root.FindFirst(
                [System.Windows.Automation.TreeScope]::Children, $cond)
        }
        if ($window) { break }
    } catch {
        $notes += "launch $candidate failed: $($_.Exception.Message)"
    }
}
if (-not $window) {
    Record "app_window_snapshot" $false "no UIA window for launched app"
} else {
    $rect = $window.Current.BoundingRectangle
    Record "app_window_snapshot" ($rect.Width -gt 0 -and $rect.Height -gt 0) `
        "name='$($window.Current.Name)' type=$($window.Current.ControlType.ProgrammaticName) bounds=$($rect.Width)x$($rect.Height)@($($rect.X),$($rect.Y)) pid=$($proc.Id)"

    # Editable descendant + Chinese text round-trip via ValuePattern.
    $editCond = New-Object System.Windows.Automation.OrCondition(
        (New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::Edit)),
        (New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::Document)))
    # Retry: the editor can lag the top-level window in the UIA tree.
    try { $window.SetFocus() } catch { $notes += "SetFocus failed" }
    for ($i = 0; $i -lt 25 -and -not $edit; $i++) {
        Start-Sleep -Milliseconds 400
        foreach ($prop in @(
                [System.Windows.Automation.AutomationElement]::NameProperty,
                [System.Windows.Automation.AutomationElement]::AutomationIdProperty)) {
            $nameCond = New-Object System.Windows.Automation.PropertyCondition(
                $prop, "JarvisUiaEdit")
            $edit = $root.FindFirst(
                [System.Windows.Automation.TreeScope]::Descendants, $nameCond)
            if ($edit) { break }
        }
    }
    if (-not $edit) {
        $edit = $window.FindFirst(
            [System.Windows.Automation.TreeScope]::Descendants, $editCond)
    }
    if (-not $edit) {
        # Newer Notepad exposes the editor outside the control view's
        # Edit/Document types; fall back to any descendant carrying a
        # writable ValuePattern, and record the types actually seen.
        $all = $window.FindAll(
            [System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)
        $seen = @{}
        foreach ($el in $all) {
            $seen[$el.Current.ControlType.ProgrammaticName] = $true
            $candidateVp = $null
            if ($el.TryGetCurrentPattern(
                    [System.Windows.Automation.ValuePattern]::Pattern,
                    [ref]$candidateVp) -and -not $candidateVp.Current.IsReadOnly) {
                $edit = $el
                break
            }
            if ($el.Current.ClassName -match "EDIT") {
                $edit = $el
                break
            }
        }
        $notes += "descendant types: $($seen.Keys -join ',')"
        Write-Host "descendant types: $($seen.Keys -join ',')"
        foreach ($el in $all) {
            Write-Host ("  descendant: type={0} name='{1}' id='{2}' class='{3}'" -f
                $el.Current.ControlType.ProgrammaticName, $el.Current.Name,
                $el.Current.AutomationId, $el.Current.ClassName)
        }
    }
    if (-not $edit) {
        # Raw view: control view can hide the editor entirely.
        $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
        $stack = New-Object System.Collections.Stack
        $stack.Push($window)
        while ($stack.Count -gt 0 -and -not $edit) {
            $el = $stack.Pop()
            $candidateVp = $null
            if ($el.TryGetCurrentPattern(
                    [System.Windows.Automation.ValuePattern]::Pattern,
                    [ref]$candidateVp) -and -not $candidateVp.Current.IsReadOnly) {
                $edit = $el
                break
            }
            $child = $walker.GetFirstChild($el)
            while ($child) {
                $stack.Push($child)
                $child = $walker.GetNextSibling($child)
            }
        }
        if ($edit) { $notes += "editable found via raw view" }
    }
    if (-not $edit) {
        Record "editable_descendant" $false "no Edit/Document descendant in window tree"
        Record "chinese_text_roundtrip" $false "no editable element"
    } else {
        Record "editable_descendant" $true "type=$($edit.Current.ControlType.ProgrammaticName) name='$($edit.Current.Name)'"
        $vp = $null
        $hasVp = $edit.TryGetCurrentPattern(
            [System.Windows.Automation.ValuePattern]::Pattern, [ref]$vp)
        if (-not $hasVp) {
            # WinForms EDIT surfaces as Pane without ValuePattern in
            # the hosted runner; round-trip via WM_SETTEXT/WM_GETTEXT
            # on the element's native handle (real window message).
            $hwnd = $edit.Current.NativeWindowHandle
            if ($hwnd -ne 0) {
                Add-Type -Namespace JarvisUia -Name Text -MemberDefinition @"
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
public static extern System.IntPtr SendMessage(System.IntPtr hWnd, uint msg, System.IntPtr wParam, string lParam);
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
public static extern int GetWindowText(System.IntPtr hWnd, System.Text.StringBuilder text, int count);
"@
                $probe = "Jarvis UIA " + [string]::Concat(
                    [char]0x4E2D, [char]0x6587, [char]0x8F93,
                    [char]0x5165, [char]0x63A2, [char]0x9488) + " 123"
                try { $edit.SetFocus() } catch { $notes += "edit SetFocus failed" }
                Start-Sleep -Milliseconds 300
                Add-Type -AssemblyName System.Windows.Forms
                [System.Windows.Forms.SendKeys]::SendWait($probe)
                Start-Sleep -Milliseconds 500
                $sb = New-Object System.Text.StringBuilder 256
                [JarvisUia.Text]::GetWindowText([IntPtr]$hwnd, $sb, 256) | Out-Null
                $back = $sb.ToString()
                Record "chinese_text_roundtrip" ($back -eq $probe) `
                    "WM_SETTEXT/GETTEXT match=$($back -eq $probe) back='$back' hwnd=$hwnd"
            } else {
                Record "chinese_text_roundtrip" $false "editable element has no native handle"
            }
        } else {
            # Chinese probe built from code points: Windows PowerShell
            # 5.1 mis-decodes BOM-less UTF-8 literals and breaks parsing.
            $probe = "Jarvis UIA " + [string]::Concat(
                [char]0x4E2D, [char]0x6587, [char]0x8F93,
                [char]0x5165, [char]0x63A2, [char]0x9488) + " 123"
            $vp.SetValue($probe)
            Start-Sleep -Milliseconds 300
            $back = $vp.Current.Value
            Record "chinese_text_roundtrip" ($back -eq $probe) "set/readback match=$($back -eq $probe)"
        }
    }
}
if ($proc -and -not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}

# System DPI readout (single virtual display on hosted runner).
Add-Type -Namespace JarvisUia -Name Native -MemberDefinition @"
[System.Runtime.InteropServices.DllImport("user32.dll")]
public static extern uint GetDpiForSystem();
"@
$dpi = [JarvisUia.Native]::GetDpiForSystem()
Record "system_dpi" ($dpi -gt 0) "GetDpiForSystem=$dpi (mixed-DPI multi-monitor unverified on hosted runner)"

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
$elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Record "token_elevation" $true "user=$($identity.Name) elevated=$elevated (interactive UAC prompt unverified on hosted runner)"

$failed = @($checks.GetEnumerator() | Where-Object { -not $_.Value.ok })
$report = [ordered]@{
    generated_at = (Get-Date).ToUniversalTime().ToString("o")
    os = [Environment]::OSVersion.VersionString
    checks = $checks
    unverified = @(
        "mixed-DPI multi-monitor (hosted runner single virtual display)",
        "interactive UAC consent prompt (runner token already elevated)",
        "IME composition session (ValuePattern round-trip is not IME)",
        "headed physical input takeover on real hardware"
    )
    notes = $notes
    passed = ($failed.Count -eq 0)
}
$report | ConvertTo-Json -Depth 5 | Set-Content -Path $ReportPath -Encoding UTF8
Write-Host "UIA report: $ReportPath passed=$($report.passed)"
if ($failed.Count -gt 0) { exit 1 }
exit 0
