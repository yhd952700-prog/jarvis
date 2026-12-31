# XiaoZhi ESP32 audit 2026-12-29

Object: 78/xiaozhi-esp32, ~35,352 stars, 70 releases,
HEAD 47d7d928. LICENSE verified MIT (repo license field
+ README: free incl. commercial); direct code use allowed
with attribution, this batch learned design only, no code
copied. Static audit of public README/license, no install,
no run, no real device/account, no external clone.

It is: ESP32-family hardware voice companion firmware +
open protocols. Device: offline wake word (ESP-SR), AEC,
Opus, expressions, camera on demand, device-side MCP
(speaker/LED/servo/GPIO). Cloud: ASR/LLM/TTS, persona,
speaker recognition, memory, cloud-side MCP. Transports
MQTT+UDP encrypted (production) / WebSocket (dev), OTA,
BluFi provisioning, 41 languages, many boards.

## Three piles
- Already stronger: approval gate/hard floor (device MCP
  actions in Jarvis need approval, theirs run direct),
  Space isolation, no default model, spend caps,
  telemetry default off, barge-in/turn-end judgements,
  companion host-mode judgement, local-first (theirs
  defaults to official cloud account).
- Missing, learned (landed): wake-gated audio streaming
  judgement. `voice_value.judged_wake_stream/
  wake_stream_may_open` sole authority: no exact wake or
  expired 120s session window = closed (mic audio never
  leaves device on a guess); fresh wake = full_duplex
  only with AEC else half_duplex; garbage = None.
- Not learning: official-cloud default + account wall,
  device MCP direct-run without approval, firmware/board
  matrix whole import (second hardware authority),
  voice cloning default surface.
- Trigger register: device MCP peripheral action
  approval judgement, OTA firmware signature/version
  judgement, provisioning (hotspot/BluFi) pairing
  judgement, expression-state mapping to mascot states,
  speaker-recognition identity judgement -- when real
  hardware companion wiring lands.

## Mockery (no forbidden zone; trade is one function)
- They have: a $5 ESP32 that wakes offline, talks
  full-duplex, moves servos via MCP, 70 releases.
  Jarvis lacks: any real hardware companion, real mic
  wiring; wake judgement landed, device still owed.
  Repaid when: real board wakes Jarvis by voice and a
  peripheral action passes approval then runs.
- They have: 41 languages + expressions on tiny LCD.
  Jarvis mascot white base, welcome card blank -- owed.
- 35k stars real firmware vs CI red / real backend not
  connected / Windows unverified / no formal package,
  Release zero -- still owed, anti-fan watching.

## Verification
Guard red first (ImportError) then green 4; narrow
regression xiaozhi+pipecat+livekit 12 passed
--noconftest labelled, terminal state per CI; ruff
F,E9 clean. Unverified: CI terminal, full conftest,
real device/mic/AEC, Windows real machine, upstream
runtime, Hughes visual check.
