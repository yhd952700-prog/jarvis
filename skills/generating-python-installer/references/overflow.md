# Generating Python Installer — Overflow

Inno Setup template and placeholders, adapted from the upstream skill. The
upstream one-click batch script and PowerShell slimming script were not
bundled: they deleted build directories recursively and invoked PowerShell
with an execution-policy bypass. Use the slimming checklist in SKILL.md,
inside a verified dist directory, with candidates listed before deletion.

## Inno Setup Script Template

Replace every `{{...}}` placeholder with user-confirmed values. Generate a
unique AppId GUID for this application (Inno Setup: Tools → Generate GUID)
and keep it stable across versions so upgrades replace the same install.

```ini
#define MyAppName "{{APP_NAME}}"
#define MyAppVersion "{{APP_VERSION}}"
#define MyAppPublisher "{{PUBLISHER}}"
#define MyAppURL "{{APP_URL}}"
#define MyAppExeName "{{EXE_NAME}}"
#define MySourceDir "{{SOURCE_DIR}}"
#define MyOutputDir "{{OUTPUT_DIR}}"
; #define MyIconPath "{{ICON_PATH}}"

[Setup]
AppId={{GENERATE_RANDOM_GUID}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
; Prefer lowest privileges; use admin only if the app truly needs
; machine-wide state, and tell the user why.
PrivilegesRequired=lowest
OutputDir={#MyOutputDir}
OutputBaseFilename=Setup_{#MyAppName}_v{#MyAppVersion}
WizardStyle=modern
#ifdef MyIconPath
SetupIconFile={#MyIconPath}
UninstallDisplayIcon={app}\{#MyAppExeName}
#endif
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
; Architecture: only 64-bit Python builds set 64-bit install mode.
; A 32-bit build must leave this commented so it installs as 32-bit and
; matches the bundled vc_redist.x86.exe.
;ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
; Add the project's installer languages as needed, for example:
; Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
Source: "{#MySourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "_nuitka_temp.exe"
; Arch-matched VC++ redistributable, from Microsoft's official page:
; Source: "vc_redist.x86.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[UninstallDelete]
Type: filesandordirs; Name: "{app}\*"

[Icons]
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
; Filename: "{tmp}\vc_redist.x86.exe"; Parameters: "/install /quiet /norestart"; Flags: runhidden waituntilterminated
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
```

## Placeholders

| Placeholder | Meaning | Example |
|---|---|---|
| `{{APP_NAME}}` | Display name | `RedInk` |
| `{{APP_VERSION}}` | Semantic version | `1.0.0` |
| `{{PUBLISHER}}` | Publisher/company name | `YourCompany` |
| `{{APP_URL}}` | Website (optional) | `https://example.com` |
| `{{EXE_NAME}}` | Main executable | `RedInk.exe` |
| `{{SOURCE_DIR}}` | Nuitka dist folder | `D:\project\dist\RedInk.dist` |
| `{{OUTPUT_DIR}}` | Installer output folder | `D:\project\output` |
| `{{ICON_PATH}}` | `.ico` path (optional) | `D:\project\icon.ico` |
| `{{GENERATE_RANDOM_GUID}}` | Unique AppId GUID, stable across versions | Inno Setup GUID tool |

## Reference Case (upstream, orientation only)

Production PySide2 desktop app, 323 MB before optimization, with OpenCV and
Playwright among the dependencies; Python 3.8 32-bit, 71 DLLs totaling
about 93 MB. Strategies that mattered: 32-bit Python (20–30% smaller),
base library zipped, test/setuptools modules excluded, Qt plugins trimmed
to the needed set, headless OpenCV. Reported optimized ranges: Tkinter +
stdlib 80–120 MB (from 150–250 MB), PyQt5/PySide2 120–250 MB (from
200–400 MB), numpy/pandas apps 180–350 MB (from 300–600 MB). Combined
LTO + anti-bloat + exclusions + slimming + 32-bit: 45–65% smaller in that
case. These are one project's measurements, not guarantees; re-measure on
the target project and report the method.

## Workflow Order

1. Confirm parameters with the user (SKILL.md step 1).
2. Compile with Nuitka; record dist size and DLL table.
3. Slim dist per the checklist; relaunch and smoke-test.
4. Analyze DLLs again; trim or replace the top contributors.
5. Package with Inno Setup; record installer size.
6. Clean-machine install/launch/uninstall verification before delivery.

## FAQ

- **Installed app does nothing on double-click** — run the exe from a
  console to see the error; check VC++ runtime arch, `--standalone`, and
  that `python3xx.dll` is in dist.
- **Installer too large** — 32-bit evaluation, module exclusions,
  anti-bloat plugin, dist slimming, DLL trimming, in that order.
- **Antivirus false positives** — avoid UPX; code signing with the user's
  own certificate is the durable fix, plus vendor whitelist submissions.
- **SmartScreen warning** — reputation builds with signed downloads over
  time; an EV certificate is a user spending decision, not a default.
- **Nuitka/MinGW fails on non-ASCII paths** — build from an ASCII path and
  set `PYTHONIOENCODING=utf-8`.
- **`_nuitka_temp.exe` in dist** — exclude it from the installer file list.
- **Heavy imports block GUI startup** — defer heavy dependencies until the
  feature that needs them is first used.
