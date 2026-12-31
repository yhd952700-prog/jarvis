"""音乐能力薄切片（2026-12-21 Hughes 新增组）：歌单/曲目元数据 +
MIDI 确定性处理。作曲生成/混音/转写等成熟开源候选与裁定见
JARVIS-2.0-OPEN-SOURCE-REGISTER.md 音乐组节；权重许可不清者
只登记不集成不下载。语音 STT/TTS 唯一权威在 src/voice/。
"""

from src.music.metadata import AudioMetadata, parse_audio_metadata
from src.music.midi import MidiError, MidiInfo, MidiNote, parse_midi, transpose_midi
from src.music.playlists import Playlist, PlaylistStore, Track

__all__ = [
    "AudioMetadata", "parse_audio_metadata",
    "MidiError", "MidiInfo", "MidiNote", "parse_midi", "transpose_midi",
    "Playlist", "PlaylistStore", "Track",
]
