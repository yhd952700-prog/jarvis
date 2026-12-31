# LANGUAGE-CHECK 2026-12-28
Residual local language judgements delegated to sole authorities
(locale_value tag / translate_value source-target):
- vision language_or_default: evil hooks crashed, fullwidth/zh_CN/zh-Hans-CN garbage. Now canonical tag or default (EN-us -> en-US).
- translate_source auto: evil hooks crashed, fullwidth auto garbage. Exact+NFKC.
- voice language_input: garbage/fullwidth rode to engine. Tag judged, else plain refusal; None/empty zh.
- plugin translate result: ZH_cn verbatim, fullwidth garbage, target auto rode. Normalized; auto source-only.
Guard tests/test_language_check_20261228.py red 4 -> green 4.
Stock bad rows not rewritten/deleted. Unverified: CI terminal, full conftest, resident old tree, Windows, real engines/accounts.
