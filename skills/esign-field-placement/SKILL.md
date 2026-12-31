---
name: esign-field-placement
description: "Deterministic method for placing signature, date, and text fields in a web e-signature composer through a browser automation session, using a fixed signature page, numeric Location panel coordinates instead of drag, and a save-as-draft default. Use when automating envelope preparation for generated agreements and you need repeatable field positions, correct per-recipient ownership, and a hard gate before anything is sent or signed."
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
  upstream_path: skills/esign-field-placement/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# E-Signature Field Placement

Numeric Location panel inputs support repeatable placement when the document
geometry and coordinate transform are verified. This skill describes field
ownership, calibration and operator gates as a written workflow contract, not
an executable browser controller or proof of browser enforcement.

## When to Use

- You generate agreements from a template (see master-agreement-generator)
  and prepare envelopes for them in a web e-signature composer.
- Field positions drift between runs, or fields land on the wrong recipient.
- You need screenshots and a draft envelope for operator review before send.
- The automation runs through an attached browser session (remote debugging
  port) rather than a vendor API.


Continued in references/overflow.md.
