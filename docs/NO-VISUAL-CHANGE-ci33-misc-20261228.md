# NO-VISUAL-CHANGE ci33-misc 2026-12-28
Boot muted text colour only (--jb5-muted #7c8794 -> #5f6b78,
contrast on #f4f6f8 3.37 -> 5.02, WCAG-AA for 12px boot work
labels, CI 52284611910 Console Readability Audit 16 low-
contrast spots). No shape, layout, entry or copy change;
boot namespace colour is not a :root design token, so
design/tokens.json mirror is byte-identical after regen
(generate_design_tokens.py --check rc0, 127 tokens).
visual-baseline scenes not updated; CI Frontend Gates /
WCAG audit is final judge.
