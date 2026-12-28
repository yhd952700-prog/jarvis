# Prompt check b (2026-12-28)
Residual shadow/invisible/evil shapes; first batch fewshot/kernel_tools/skill_prompt not redone. Sole authority `src/common/prompt_value.py`.
- Evil str subclass strip/split hooks crashed prompt judgement: exact str only.
- Bidi/invisible controls and lone surrogates rode into model instructions: Cc/Cf/Cs/Zl/Zp stripped, newline/tab/ZWNJ/ZWJ kept, café/★ kept.
- Evil list iteration / evil tool name property crashed tool prompt; unbounded tool list: exact list/tuple, bounded 1000, judged non-empty name required, `prompt_attr` safe reads in kernel_tools name/description/schema.
- Evil mapping get hook crashed few-shot: plain exact dict copy only.
Guard `tests/test_prompt_check_b_20261228.py` red 4 green 4. Stock bad rows not rewritten/deleted. Unverified: CI terminal, full conftest, resident old tree, Windows real machine, real model.
