"""danger-check guards: plain-spelling escalation/danger bypasses.

Probe-proven 2026-12-27: format.exe / flag-first format, erase/ri
aliases, mixed rm long/short flags, shutdown /p, disk cmdlets,
shadow/backup deletion, cipher wipe, event-log clearing, sudo/gsudo,
psexec -s, net account creation and HKLM property cmdlets all read
as ordinary commands. String-layer judgement only; encoded or
child-generated commands remain out of scope by design (danger.py).
"""
from src.ai.host_command.danger import classify


def test_escalation_plain_spellings_not_bypassed():
    for cmd in (
        "sudo cmd",
        r"C:\Windows\System32\sudo.exe del /s C:\data",
        "gsudo cmd",
        "psexec -s cmd",
        "psexec.exe \\\\host -s cmd",
        "net user bob Pass123 /add",
        "net localgroup administrators bob /add",
        "net.exe user bob /delete",
        r"Set-ItemProperty -Path HKLM:\Software\X -Name Y -Value 1",
        r"New-ItemProperty HKLM:\Software\X Y 1",
        r"Remove-ItemProperty -Path Registry::HKEY_LOCAL_MACHINE\Software\X -Name Y",
    ):
        assert classify(cmd).is_escalation, cmd


def test_danger_delete_and_disk_plain_spellings():
    for cmd in (
        "format.exe C:",
        "format /Q C:",
        r"C:\Windows\System32\format.com /q D:",
        r"erase /s /q C:\data",
        r"ri -Recurse -Force C:\data",
        "rm -r --force /data",
        "rm --recursive -f /data",
        "rm -f --recursive /data",
        "rm --force -r /data",
        "Format-Volume -DriveLetter C",
        "Clear-Disk -Number 0 -RemoveData",
        "Remove-Partition -DiskNumber 0 -PartitionNumber 1",
        "Initialize-Disk -Number 1",
    ):
        assert classify(cmd).is_dangerous, cmd


def test_danger_system_plain_spellings():
    for cmd in (
        "shutdown /p",
        "shutdown /g /t 0",
        "vssadmin delete shadows /all /quiet",
        "wbadmin delete catalog -quiet",
        "cipher /w:C:\\",
        "wevtutil cl System",
        "wevtutil.exe clear-log System",
        "Clear-EventLog -LogName System",
        r"takeown /f C:\Windows /r",
        r"icacls C:\Windows /grant everyone:F /t",
        "taskkill /f /im lsass.exe",
    ):
        assert classify(cmd).is_dangerous, cmd


def test_ordinary_commands_stay_ordinary():
    for cmd in (
        "echo hello",
        "git status",
        "rm file.txt",
        "del file.txt",
        "erase file.txt",
        "Remove-Item file.txt",
        "ri file.txt",
        "shutdown /a",
        "net user bob",
        "net localgroup administrators",
        r"icacls C:\data",
        r"Get-ItemProperty -Path HKLM:\Software\X",
        "taskkill /f /im node.exe",
        "format --help",
        "cipher /e C:\\data\\file.txt",
        "vssadmin list shadows",
    ):
        report = classify(cmd)
        assert report.escalation is None, cmd
        assert report.dangerous is None, cmd
