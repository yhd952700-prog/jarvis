import csv, hashlib, json, struct, wave
from src.documents.wav_job import export_wav_csv

def make_wav(path, channels=1, rate=8000, width=2, frames=8000):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels); w.setsampwidth(width); w.setframerate(rate)
        frame = struct.pack("<h", 0) * channels if width == 2 else b"\x80" * channels
        w.writeframes(frame * frames)

def test_wav_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    make_wav(src / "a.wav", channels=1, rate=8000, frames=8000)
    make_wav(src / "b.wav", channels=2, rate=44100, frames=22050)
    (src / "bad.wav").write_bytes(b"not a wav")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "音频.csv"
    m = export_wav_csv(src, out)
    assert m["converted"] == 2 and m["tracks"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["source"] == "a.wav" and rows[0]["channels"] == "1"
    assert rows[0]["sample_rate"] == "8000" and rows[0]["duration_seconds"] == "1.000"
    assert rows[0]["sample_width_bytes"] == "2" and rows[0]["frames"] == "8000"
    assert rows[1]["channels"] == "2" and rows[1]["duration_seconds"] == "0.500"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["tracks"] == 2

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_wav_csv(src, out); assert False
        except ValueError:
            pass
