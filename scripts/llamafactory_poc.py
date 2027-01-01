"""LLaMA-Factory whole-official-set POC (Actions heavy runner only).

重活预检 (precheck, all verified before install):
- Python >=3.11 (llamafactory 0.9.5). Official usage:
  pip install llamafactory, then llamafactory-cli train
  <config.yaml> / llamafactory-cli webui (LlamaBoard).
- CPU torch backend avoids multi-GB CUDA payload on the
  GPU-less runner; real fine-tuning needs a GPU and model
  weights (own licences) and is NOT_VERIFIED here.
- Tiny random Llama model (hf-internal-testing, MB-scale)
  + 8-row alpaca dataset prove the official train loop:
  dataset registry, template, LoRA adapter save. Loss
  quality on a random tiny model proves nothing about
  real training quality.
- WebUI never started here: LlamaBoard binds wide with no
  login by default; any future use must pin 127.0.0.1.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROWS = [
    {"instruction": "Say hello.", "input": "", "output": "Hello."},
    {"instruction": "Say bye.", "input": "", "output": "Bye."},
    {"instruction": "Name a color.", "input": "", "output": "Blue."},
    {"instruction": "Name a fruit.", "input": "", "output": "Apple."},
    {"instruction": "Count to two.", "input": "", "output": "One, two."},
    {"instruction": "Say yes.", "input": "", "output": "Yes."},
    {"instruction": "Say no.", "input": "", "output": "No."},
    {"instruction": "Say thanks.", "input": "", "output": "Thanks."},
]

CONFIG = """\
model_name_or_path: hf-internal-testing/tiny-random-LlamaForCausalLM
stage: sft
do_train: true
finetuning_type: lora
lora_rank: 4
lora_target: all
disable_gradient_checkpointing: true
dataset: jarvis_tiny
dataset_dir: {dataset_dir}
template: default
cutoff_len: 64
overwrite_cache: true
preprocessing_num_workers: 1
dataloader_num_workers: 0
output_dir: {output_dir}
logging_steps: 1
save_steps: 1000
plot_loss: false
overwrite_output_dir: true
per_device_train_batch_size: 2
gradient_accumulation_steps: 1
learning_rate: 1.0e-4
num_train_epochs: 1.0
max_steps: 2
lr_scheduler_type: constant
bf16: false
fp16: false
pure_bf16: false
use_cpu: true
report_to: none
seed: 42
"""


def main() -> int:
    assert sys.version_info >= (3, 11), sys.version
    import llamafactory

    print("llamafactory module:", llamafactory.__file__)
    cli = str(Path(sys.executable).parent / "llamafactory-cli")
    ver = subprocess.run([cli, "version"], capture_output=True,
                         text=True, timeout=300)
    print(ver.stdout[-2000:], ver.stderr[-2000:])
    assert ver.returncode == 0, ver.returncode

    work = Path(tempfile.mkdtemp(prefix="llamafactory-poc-"))
    data_dir = work / "data"
    data_dir.mkdir()
    (data_dir / "jarvis_tiny.json").write_text(json.dumps(ROWS))
    (data_dir / "dataset_info.json").write_text(json.dumps(
        {"jarvis_tiny": {"file_name": "jarvis_tiny.json"}}))
    out_dir = work / "out"
    config = work / "train.yaml"
    config.write_text(CONFIG.format(dataset_dir=data_dir,
                                    output_dir=out_dir))
    env = dict(os.environ)
    env["HF_HUB_DISABLE_TELEMETRY"] = "1"
    env["DISABLE_VERSION_CHECK"] = "1"
    proc = subprocess.run([cli, "train", str(config)], env=env,
                          capture_output=True, text=True, timeout=1800)
    print(proc.stdout[-6000:])
    print(proc.stderr[-6000:])
    assert proc.returncode == 0, proc.returncode
    adapters = sorted(out_dir.rglob("adapter_model*"))
    print("adapter files:", [str(p) for p in adapters])
    assert adapters, "no LoRA adapter saved"
    print("PASS llamafactory-cli train whole official set "
          "(tiny random model, CPU, 2 steps, LoRA adapter "
          "saved); real GPU fine-tune NOT_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
