"""data-check-b guards: label homoglyphs, feedback-id reserved/
namespace spellings, encoded-blob secret text, unbounded evil
mapping keys, garbage-value rows blocking ids."""
import time
import uuid
from collections.abc import Mapping

from src.common.data_value import (
    dataset_fields_or_none, feedback_fields_or_none)
from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService

U = str(uuid.uuid4())


def _fields(**kw):
    base = dict(sample_id=U, input_="hello world", context=None,
                output="answer text", label="alice",
                quality=0.5, created_at="2026-01-01T00:00:00Z")
    base.update(kw)
    return dataset_fields_or_none(**base)


def _feedback(**kw):
    base = dict(feedback_id="fb-1", input_context="q text",
                ai_output="a text", human_label="alice",
                score=0.5, created_at="2026-01-01T00:00:00Z")
    base.update(kw)
    return feedback_fields_or_none(base)


def test_label_mixed_homoglyph_refused():
    # Small-caps / Cherokee lookalikes mixed with ASCII split
    # one class beside the bare label (Cyrillic/Greek already
    # refused); pure-script and accented labels keep.
    for bad in ("ᴀlice", "aliceᴀ", "Ꭺlice"):
        assert _fields(label=bad) is None, bad
    for good in ("alice", "café", "中文", "Москва"):
        assert _fields(label=good) is not None, good


def test_feedback_id_reserved_namespace_refused():
    for bad in ("«null»", "subject:alice", "login:alice",
                "chief:alice", "human:alice", "bot:alice"):
        assert _feedback(feedback_id=bad) is None, bad
        assert _feedback(agent_id=bad) is None, bad
    for good in ("fb-1", "task.1", "alice", "alice/bob"):
        assert _feedback(feedback_id=good) is not None, good


def test_encoded_blob_secret_text_refused():
    # Reversed / contiguous-hex / spaced-hex secret shapes are
    # the same secret any downstream decoder recovers.
    for bad in ("9876543210zyxwvutsrqponmlkji-ks",
                "736b2d6162636465666768696a6b6c6d6e6f70"
                "7172737475767778797a",
                "73 6b 2d 61 62 63 64 65 66 67 68 69 6a 6b "
                "6c 6d 6e 6f 70 71 72 73 74 75 76 77 78 79 7a"):
        assert _fields(input_=bad) is None, bad
    for good in ("hello world this is fine",
                 "the password manager is useful",
                 "token count is 3"):
        assert _fields(input_=good) is not None, good


def test_evil_mapping_keys_bounded():
    class EvilMap(Mapping):
        def __getitem__(self, key):
            raise KeyError(key)

        def __iter__(self):
            return iter(())

        def __len__(self):
            return 0

        def keys(self):
            return range(10 ** 8)

    # Must refuse from a bounded scan, never materialise keys.
    start = time.monotonic()
    assert feedback_fields_or_none(EvilMap()) is None
    assert time.monotonic() - start < 5


def test_garbage_value_row_does_not_block_id():
    svc = DatasetService()
    svc._samples[uuid.UUID(U)] = "garbage"
    assert svc.all_samples() == []
    svc.add_sample(DatasetSample(
        sample_id=U, input="q", output="a", label="alice"))
    assert len(svc.all_samples()) == 1
