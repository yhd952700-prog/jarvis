"""Face 11 POC: sherpa-onnx whole official package, official usage.

Run on the tools-verify CI runner after hash-pinned install of
packaging/ci-sherpa-poc-requirements.txt. Exercises the official
SpeakerEmbeddingManager (add/search/verify) and the official config
classes the shipped voice face uses (KeywordSpotter VAD voiceprint
diarization) without model files: config construction only, no
fabricated recognition. FunASR stays a pinned dev preset (status
only, never imported here): installing its 76-dependency tree as a
second shipped STT authority is explicitly not this face.
"""
from __future__ import annotations

import importlib.metadata


def main() -> None:
    import sherpa_onnx

    version = importlib.metadata.version("sherpa-onnx")
    assert version == "2.0.4", version

    # Official speaker manager: enroll two speakers, search + verify.
    manager = sherpa_onnx.SpeakerEmbeddingManager(4)
    assert manager.add("alice", [1.0, 0.0, 0.0, 0.0])
    assert manager.add("bob", [0.0, 1.0, 0.0, 0.0])
    assert manager.num_speakers == 2
    assert "alice" in manager.all_speaker_names
    assert manager.search([0.99, 0.01, 0.0, 0.0], threshold=0.5) == "alice"
    assert manager.verify("bob", [0.0, 1.0, 0.0, 0.0], threshold=0.5)
    assert not manager.verify("bob", [1.0, 0.0, 0.0, 0.0], threshold=0.5)
    assert manager.remove("bob")
    assert manager.num_speakers == 1

    # Official config classes used by the shipped voice face.
    vad = sherpa_onnx.VadModelConfig()
    vad.silero_vad.model = "silero_vad.onnx"
    vad.sample_rate = 16000
    assert vad.sample_rate == 16000
    extractor = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
        model="speaker.onnx", num_threads=2, provider="cpu")
    assert extractor.model == "speaker.onnx"
    diarization = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model="segmentation.onnx")),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model="speaker.onnx"),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=2))
    assert diarization.clustering.num_clusters == 2
    for name in ("KeywordSpotter", "VoiceActivityDetector",
                 "SpeakerEmbeddingExtractor", "OfflineSpeakerDiarization"):
        assert hasattr(sherpa_onnx, name), name
    print(f"SHERPA POC PASS version={version} manager=add/search/verify "
          "configs=vad/extractor/diarization classes=kws/vad/voiceprint/diarization")


if __name__ == "__main__":
    main()
