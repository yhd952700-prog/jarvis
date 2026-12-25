---
name: generating-python-installer
description: "Commercial-grade Python installer for Windows: Nuitka standalone compilation, dist slimming, DLL footprint analysis, and Inno Setup packaging for the smallest, fastest-starting installer. Use when a Python app must ship as a minimal Windows installer with size or startup optimization; not for basic script-to-exe conversion or non-Windows packaging. 中文触发：Nuitka 极限优化、Python 商业打包、dist 瘦身、DLL 分析、最小安装包。"
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/generating-python-installer/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Generating Python Installer (Commercial-Grade)

Goal: the smallest, fastest-starting, cleanest Windows installer for a
Python app. Core approach: **Nuitka folder mode (standalone dist) + Inno
Setup packaging** — no single-file builds, no stray console window.

## When to Activate

Activate when the user explicitly asks for advanced Python packaging or
size/startup optimization on Windows:

- Nuitka extreme / commercial-grade compilation, smallest-size or
  fastest-startup builds
- `dist` folder slimming, DLL footprint analysis, 32-bit vs 64-bit size
  tradeoffs
- Inno Setup packaging with full metadata and a clean, residue-free
  uninstall

This skill targets advanced size/startup optimization — not basic one-file
"script to exe" conversion.

## Safety Boundaries

- Build, slimming, and packaging commands run only within the user's
  authorization and the project's approval gates. This skill is guidance,
  not execution authority.
- Slimming deletes files: only inside a verified build-output `dist`
  directory the user named, never in a source tree. List what will be
  removed and its size first; keep the pre-slim build reproducible so a
  bad deletion is recoverable by rebuilding.
- Never bypass script execution policy, never download installers or
  runtimes from unofficial mirrors, and never bundle credentials, keys, or
  user data into the installer.
- Code-signing certificates and publisher identity are the user's spending
  and identity decisions; present options, do not purchase or impersonate.
- Prefer per-user install with lowest privileges; require admin only when
  the app genuinely needs machine-wide state, and say why.

## How It Works

1. **Confirm build parameters** — app name, version, publisher, exe name,
   source/output dirs, icon, optional URL. Never auto-fill; ask the user
   and wait for explicit values (or an explicit "skip" for optional ones).
2. **Verify the source build** — console disabled
   (`--windows-console-mode=disable`), LTO enabled (`--lto=yes`), matching
   VC++ runtime present. Inno Setup only packages; it cannot fix a build
   that shows a console window or lacks its runtime.
3. **Compile with Nuitka** using the module-exclusion and plugin strategy
   below.
4. **Slim the `dist` folder** — strip debug symbols, caches, tests, and
   docs, with safeguards for runtime-required metadata.
5. **Analyze DLLs** to find and trim the largest dependencies.
6. **Package with Inno Setup** — LZMA2 ultra compression, full metadata,
   residue-free uninstall, arch-matched VC++ redistributable.
7. **Verify on a clean machine or VM** — install, launch, exercise the main
   flow, uninstall, confirm no residue. An installer that only works on
   the build machine is not done.

## Examples

- "用 Nuitka 把这个 PySide2 项目打成最小体积的商业安装包" → full workflow:
  evaluate 32-bit, exclude WebEngine/3D/Charts, slim `dist`, package with
  Inno Setup.
- "我的 exe 有 400 MB，怎么瘦身到一半" → analyze DLLs, switch to
  `opencv-python-headless`, drop `opengl32sw`, apply `dist` slimming.
- "安装后在纯净系统打不开" → ensure the matching-arch VC++ redistributable
  is bundled or statically linked.

## 32-bit vs 64-bit

32-bit builds are typically 20–30% smaller (python DLL, Qt, numpy all
shrink). Recommend 32-bit only when all hold: memory use under ~2 GB, no
files over ~2 GB, ordinary office PCs as targets, and every dependency
still ships 32-bit wheels. Otherwise stay 64-bit; size never justifies a
build that cannot run the workload. Install the matching Python from
python.org and build with that interpreter explicitly, for example
`py -3.12-32 -m nuitka --standalone ...`.

## Module Exclusions

Usually safe to exclude when the app does not use them at runtime — verify
against the app's imports and plugin loading before excluding:

```text
unittest, test, pytest, _pytest, doctest, pdb, pdbpp,
setuptools, pip, distutils, pkg_resources,
email.mime, http.server, xmlrpc, pydoc
```

GUI builds: exclude unused Qt modules (WebEngine, 3D, Charts are the usual
weight), keep only needed Qt plugins (`sensible, styles, platforms`), and
prefer headless variants of heavy libraries (for example
`opencv-python-headless`). Typical Nuitka shape:

```bash
nuitka --standalone --windows-console-mode=disable --lto=yes \
  --enable-plugin=anti-bloat --enable-plugin=tk-inter \
  --noinclude-pytest-mode=nofollow --noinclude-setuptools-mode=nofollow \
  --nofollow-import-to=unittest,test,pytest,_pytest,doctest,pdb \
  --python-flag=no_docstrings \
  --output-dir=dist --windows-icon-from-ico=icon.ico \
  --remove-output main.py
```

Swap the GUI plugin for the framework in use (`pyqt5`, `pyside2`, ...).
Expected sizes from the upstream reference case: Tkinter + stdlib roughly
80–120 MB optimized; PyQt5/PySide2 roughly 120–250 MB. Treat these as
orientation, not promises; measure the actual build.

## Dist Slimming Checklist

Inside the verified `dist` output only, after listing candidates and sizes:

- Debug symbols (`.pdb`), type stubs (`.pyi`), `__pycache__`, `.pyc` files
- Bundled test suites, docs, and examples of third-party packages
- `.dist-info` metadata beyond what runtime version checks need — keep
  `METADATA`/`RECORD` entries the app or its plugins actually read
- Known-dead weight such as `opengl32sw.dll` when software GL is unused

Re-launch the slimmed build and run the main flow before packaging; a
slimming step that breaks startup is reverted by rebuilding, not patched.

## DLL Analysis

List DLLs by size, identify the top contributors, and for each decide:
needed as-is, replaceable by a headless/lighter variant, or removable.
Re-check after slimming; report before/after totals with the method used.

## VC++ Runtime

Either static-link where the toolchain supports it, or bundle the
arch-matched Microsoft VC++ redistributable (x86 for 32-bit builds, x64
for 64-bit) from Microsoft's official page and install it silently as part
of setup. A missing runtime is the classic "double-click does nothing" on
clean systems.

## Inno Setup Packaging

Use LZMA2 ultra compression with solid compression, full metadata (name,
version, publisher, URL, icon, a unique AppId GUID generated for this app),
desktop/start-menu icons as opt-in tasks, and an uninstall that removes
the install directory cleanly. Set the 64-bit install mode directive only
for 64-bit builds; a 32-bit build installs as 32-bit and matches the x86
redistributable. Template and placeholder table: see
[references/overflow.md](references/overflow.md).

FAQ and expected effects: see [references/overflow.md](references/overflow.md).
