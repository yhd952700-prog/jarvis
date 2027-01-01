"""LLaMA-Factory fine-tune status single exit (逐面换开源微调面).

选一: LLaMA-Factory (hiyouga/LlamaFactory, Apache-2.0 whole
repo incl. LlamaBoard WebUI, PyPI whole official set, pinned
0.9.5, Python >=3.11) over Unsloth (dual licence: Apache-2.0
core but AGPL-3.0 Studio/CLI parts and unsloth-zoo LGPL/AGPL
mix, restricted per ledger, design only). Whole official
usage = pip install llamafactory + llamafactory-cli train
<config.yaml> (stage sft, finetuning_type lora) / webui,
proven by scripts/llamafactory_poc.py on the finetune-verify
Actions runner (heavy: torch + model weights, never here).

Boundary (honest, no fake green): shipped fine-tune authority
stays src/ai/distill_finetune.py governance (channel registry,
cost cap, job store; real channels refuse submission, stub
only, no real training). LLaMA-Factory is a second training
authority with its own CLI/WebUI/dataset registry; real
training needs a GPU, model weights with their own licences,
and paid-distillation approval (parked). Wiring it needs an
authority ruling first. This exit only reports status; zero
self-built lines deleted.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["llamafactory_status"]


def llamafactory_status() -> dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'LLaMA-Factory', 'Apache-2.0', ('llamafactory-cli',),
        'runs_llamafactory',
        'status only; Apache-2.0 whole official set 0.9.5 '
        'evaluated over Unsloth (dual Apache-2.0/AGPL-3.0, '
        'restricted, design only); heavy torch + GPU model '
        'weights, Actions POC only, distill_finetune stays '
        'shipped fine-tune authority, authority ruling owed '
        'before wiring, zero self-built deleted',
        pinned_version='0.9.5')
