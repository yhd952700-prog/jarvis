"""TTS face POC: VoxCPM whole official package, official usage.

Heavy precheck (Actions only, never the 1.5-core host):
- Python >=3.10,<3.13 (Jarvis/CI 3.12 OK)
- torch >=2.5,<2.16: 2.16 removed torch.jit.script and breaks
  voxcpm import (upstream issue 496); CPU wheel index on the
  CPU runner avoids multi-GB CUDA payload
- voxcpm==2.0.3 from PyPI (whole official set, Apache-2.0)
- smallest official weights openbmb/VoxCPM-0.5B (Apache-2.0)
  downloaded by from_pretrained; disk checked in workflow
- load_denoiser=False: no extra denoise model download
Asserts real synthesized audio: sample rate, duration, finite
samples, non-silent RMS. No fabricated TTS.
"""
from __future__ import annotations

import importlib.metadata
import math
import time


def main() -> None:
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM

    version = importlib.metadata.version("voxcpm")
    assert version == "2.0.3", version
    torch_version = torch.__version__
    major_minor = tuple(int(p) for p in torch_version.split(".")[:2])
    assert (2, 5) <= major_minor < (2, 16), torch_version
    print(f"voxcpm={version} torch={torch_version} "
          f"cuda={torch.cuda.is_available()}")

    start = time.time()
    model = VoxCPM.from_pretrained(
        "openbmb/VoxCPM-0.5B", load_denoiser=False,
        optimize=False, device="cpu")
    print(f"model loaded in {time.time() - start:.1f}s")

    start = time.time()
    wav = model.generate(
        text="Jarvis voice check.",
        cfg_value=2.0, inference_timesteps=10,
        normalize=False, denoise=False, retry_badcase=False)
    elapsed = time.time() - start
    sample_rate = int(model.tts_model.sample_rate)
    samples = [float(x) for x in wav]
    assert sample_rate > 0, sample_rate
    assert len(samples) > sample_rate // 2, len(samples)
    assert all(math.isfinite(x) for x in samples)
    rms = math.sqrt(sum(x * x for x in samples) / len(samples))
    assert rms > 1e-4, rms
    sf.write("/tmp/voxcpm_poc.wav", samples, sample_rate)
    print(f"PASS voxcpm TTS sr={sample_rate} "
          f"duration={len(samples) / sample_rate:.2f}s "
          f"rms={rms:.4f} synth={elapsed:.1f}s")


if __name__ == "__main__":
    main()
