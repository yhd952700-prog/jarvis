"""Audio metadata summary sole authority (patrol takeover112).

Direct use of tinytag (MIT, Copyright (c) 2014-2026 Tom
Wallroth, Mat (mathiascode), et al.): summarise audio bytes
(MP3/FLAC/OGG/OPUS/WAV/AIFF/MP4/WMA) in memory only. Tag
values (title/artist/album/...) are never returned, only
presence flags. Fail-closed: non-bytes/empty/oversize input
or unsupported/unparseable audio -> None.
"""

_MAX_BYTES = 20 * 1024 * 1024
_TAG_FIELDS = ("title", "artist", "album", "albumartist",
               "composer", "genre", "year", "track", "disc",
               "comment", "lyrics")


def audio_tag_summary(data):
    if type(data) not in (bytes, bytearray):  # exact: evil bytes bool/len hooks never run
        return None
    if not data or len(data) > _MAX_BYTES:
        return None
    import io

    from tinytag import TinyTag
    try:
        tag = TinyTag.get(file_obj=io.BytesIO(bytes(data)))
    except Exception:
        return None
    if tag is None or (tag.duration is None
                       and tag.samplerate is None):
        return None
    out = {
        "duration_s": (round(float(tag.duration), 3)
                       if tag.duration is not None else None),
        "bitrate_kbps": (round(float(tag.bitrate), 1)
                         if tag.bitrate is not None else None),
        "sample_rate": tag.samplerate,
        "channels": tag.channels,
        "filesize": tag.filesize,
    }
    present = 0
    for field in _TAG_FIELDS:
        has = getattr(tag, field, None) is not None
        out["has_" + field] = bool(has)
        present += bool(has)
    out["tag_field_count"] = present
    return out
