---
name: litert-google-tensor
description: "Four scriptable workflows for Pixel TPUs:"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: platform-devices
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/platform-devices/litert-google-tensor/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# LiteRT on Google Tensor: compile, benchmark, package for apps

Four scriptable workflows for Pixel TPUs:

1.  **Compile** a plain `.tflite` into a Google Tensor AOT-compiled `.tflite`
    with the public LiteRT Python API (`ai_edge_litert.aot`), locally on Linux
    `x86_64` or on a Google Colab VM (`--colab`, via `google-colab-cli`) when
    the user is on macOS/Windows or lacks a Linux box.
2.  **Benchmark** a compiled model on a connected Pixel with LiteRT's
    `benchmark_model`, NPU-only, optionally next to a CPU baseline, including
    TPU tile time (pure TPU compute time) and TPU energy per inference.
3.  **Package** compiled builds for an Android (Gradle) app as a Google Play AI
    pack with the Google Tensor NPU runtime and a Kotlin loader (or, for an app
    that already ships Google Tensor builds, only the files to replace), apply
    the plan to the project when the user agrees, and check the app on a Pixel.
4.  **Benchmark an LLM bundle** (`.litertlm`) that is already compiled for
    Google Tensor: tokens per second, time to first token and memory with the
    public LiteRT-LM runtime ([LiteRT-LM bundles](#litert-lm-bundles-litertlm)).

Everything runs synchronously; the scripts never start background processes
and always clean up what they pushed to the phone or allocated on Colab.
Paths below are relative to this skill's directory (`SKILL_DIR`).

Path | Purpose
---- | -------
[assets/versions.json](assets/versions.json) | LiteRT versions the scripts use (single source)
[scripts/check_compiled.py](scripts/check_compiled.py) | Is this `.tflite` already Tensor-compiled?
[scripts/compile_model.py](scripts/compile_model.py) | AOT compile (local Linux `x86_64` or `--colab`)
[scripts/benchmark_on_device.py](scripts/benchmark_on_device.py) | adb push -> benchmark -> parse -> cleanup
[scripts/package_ai_pack.py](scripts/package_ai_pack.py) | Compiled builds -> AI pack + Gradle modules for an app, or an update of one
[scripts/install_and_verify.py](scripts/install_and_verify.py) | Build the app, install it like Google Play, read the NPU/CPU result
[scripts/inspect_litertlm.py](scripts/inspect_litertlm.py) | Which parts of a `.litertlm` are Tensor-compiled, for which SoC
[scripts/benchmark_litertlm.py](scripts/benchmark_litertlm.py) | `.litertlm` on the NPU: push, text/image/audio runs, report, cleanup
[assets/templates/](assets/templates/) | Gradle, Kotlin, `INTEGRATION.md` and `UPDATE.md` templates (`package_ai_pack.py`)
[references/compile-flags.md](references/compile-flags.md) | API, compiler flags, script options, `--colab`
[references/benchmark-flags.md](references/benchmark-flags.md) | What the benchmark runs, binaries, writing the report, example output
[references/app-integration.md](references/app-integration.md) | Packaging for an app: contents, checks, delivery modes, applying the plan, checking on a Pixel
[references/litertlm-benchmark.md](references/litertlm-benchmark.md) | LiteRT-LM bundles: parameters, options, exit codes, report
[references/litertlm-metrics.md](references/litertlm-metrics.md) | What each LiteRT-LM number means, example output
[references/troubleshooting.md](references/troubleshooting.md) | Symptom -> fix tables
[references/remote-devices-ddp.md](references/remote-devices-ddp.md) | Steps 3 and 7 on a remote Pixel in Developer Device Platform (DDP)
[references/contributing.md](references/contributing.md) | Maintainers: adopting a new LiteRT release

Every script supports `--help` and `--dry-run` and is Python 3 standard library
only (any `python3`), except two that import LiteRT: a local compile
(`compile_model.py` without `--colab`, `--dry-run` or `--print-install`) must
use the venv's interpreter (`<venv>/bin/python SKILL_DIR/scripts/...`), and a
real `package_ai_pack.py` run (not `--dry-run` or `--check-project`) needs a
Python with `ai-edge-litert` (the compile venv works; no Beta SDK needed).

## Prerequisites (tell the user up front)

| Need | Compile (local) | Compile (`--colab`) | Benchmark | Package (app) |
|---|---|---|---|---|
| **Google Tensor SDK Beta access** - sign up at https://services.google.com/fb/forms/tensor_ml_sdk_experimental_access (overview: https://developers.google.com/edge/litert/next/tensor-sdk). Google emails a download link for `litert_plugin_compiler.tar.gz`; the compiler cannot be installed without it. | required | required (`--sdk-tarball` or `--sdk-url`) | - | - |
| Host OS | Linux **x86_64**, >= 16 GB RAM | any OS (`colab` CLI on PATH; runs on a remote Colab Linux `x86_64` VM) | any OS with `adb` | any OS where `ai-edge-litert` installs (the compile venv's Linux `x86_64` host works) |
| Python environment | Local venv with `ai-edge-litert` + `ai-edge-litert-sdk-google-tensor` at the version in `versions.json` (`compile_model.py --print-install`) | Any local `python3` + `google-colab-cli` (`compile_model.py --print-install --colab`); SDK is installed on the Colab VM automatically | any `python3` (stdlib only) | a Python with `ai-edge-litert` (the compile venv works; the SDK package is not needed) |
| `adb` on PATH, Pixel 10/11 with USB debugging enabled | - | - | required | step 7 (install and check the app) |
| No Pixel of your own: a remote Pixel in Developer Device Platform (DDP), billed to your Google Cloud project, via the `developer-device-platform-device-streaming` skill ([references/remote-devices-ddp.md](references/remote-devices-ddp.md)) | - | - | instead of USB | instead of USB (step 7) |
| A JDK the app's Gradle supports (`JAVA_HOME`), the Android SDK, the project's `./gradlew` | - | - | - | steps 6-7 (build, install); bundletool is downloaded once |
| `libLiteRtDispatch_GoogleTensor.so` - downloaded automatically from the public LiteRT binaries bucket (same directory as `benchmark_model`), or supplied with `--dispatch-lib` | - | - | required | - (the app gets it from Google Maven) |
| Internet | once for `pip install` | required (Colab VM + `pip install`) | once to fetch `benchmark_model` + dispatch lib (cached in `~/.cache/litert-google-tensor/`) unless supplied locally | - (the app's Gradle build downloads the LiteRT Maven artifacts) |

Supported targets: `Tensor_G5` (Pixel 10 family) and `Tensor_G6` (Pixel 11
family), as listed by the public Tensor SDK docs; Pixel 9 and older are not.

## Step 0 - Collect parameters

Ask the user only for what is missing; never invent values:

Parameter                           | How to get it
----------------------------------- | -------------
Model path                          | Absolute path to the `.tflite`. Confirm it exists. A `.litertlm` LLM bundle follows [LiteRT-LM bundles](#litert-lm-bundles-litertlm) instead.
Goal                                | check only, compile only, benchmark only, compile + benchmark, or package for an app (step 5). Infer it from the request ("how fast is it on the TPU vs CPU" = compile if needed + benchmark with a CPU baseline; "put it in my app" / "deploy it" = package); do not add an unrequested device run.
Target SoC                          | For a **compile**, the user's stated device wins (Pixel 10 family = `Tensor_G5`, Pixel 11 family = `Tensor_G6`), even if a different Pixel is attached. For a **benchmark**, the attached phone decides: `adb shell getprop ro.soc.model` -> `Tensor G5` => `Tensor_G5`, `Tensor G6` => `Tensor_G6` (the benchmark script reads and enforces this itself).
