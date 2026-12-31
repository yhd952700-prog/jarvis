"""claude-mem audit guard: <private> blocks never reach storage.

Learned design (Apache-2.0, thedotmack/claude-mem): private blocks in
prompt/tool text are removed before storage, search and sync.  Jarvis
memory authority had no such judgement.  Fail-closed: an unclosed
private tag drops the rest of the text, garbage reads None.
"""
from src.common.memory_value import strip_private_blocks


def test_private_block_removed():
    assert strip_private_blocks("keep <private>secret</private> keep2") == "keep  keep2"


def test_unclosed_private_drops_rest():
    assert strip_private_blocks("keep <private>secret forever") == "keep "


def test_case_and_nested_variants():
    assert strip_private_blocks("a<PRIVATE>x<private>y</private>z</PRIVATE>b") == "ab"


def test_garbage_reads_none():
    assert strip_private_blocks(None) is None
    assert strip_private_blocks(123) is None
    assert strip_private_blocks(b"<private>x</private>") is None
    assert strip_private_blocks("plain text") == "plain text"
