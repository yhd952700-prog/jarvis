"""FastStream AsyncAPI spec single exit (faststream, Apache-2.0).

Hughes 2026-12-30 global hot patrol8: faststream (5,414 stars,
Apache-2.0, wheel LICENSE read) was a missed hot house -- Jarvis
had queue clients (pika/kafka/nats) but no typed message-framework
organ.  Used directly as a library; ``faststream_spec_check``
registers the pasted NATS subjects on the upstream ``NatsBroker``
(nats-py already shipped) and generates the upstream AsyncAPI
specification, returning only counts so Hughes can verify a
subject layout from the tools page without connecting anywhere.
Fail-closed: bad input -> None.
"""

from __future__ import annotations

import re

__all__ = ["faststream_spec_check"]

_MAX_LEN = 4096
_MAX_SUBJECTS = 32
_SUBJECT_RE = re.compile(r"^[A-Za-z0-9_\-]+(\.[A-Za-z0-9_\-*]+)*$")


def faststream_spec_check(text: object) -> dict | None:
    """AsyncAPI spec summary for a subject list, or ``None``."""
    if not isinstance(text, str) or not text.strip():
        return None
    if len(text) > _MAX_LEN:
        return None
    subjects = [s.strip() for s in re.split(r"[,\n]", text) if s.strip()]
    if not subjects or len(subjects) > _MAX_SUBJECTS:
        return None
    if len(set(subjects)) != len(subjects):
        return None
    if any(len(s) > 128 or not _SUBJECT_RE.match(s) for s in subjects):
        return None
    from faststream import FastStream
    from faststream.nats import NatsBroker

    broker = NatsBroker("nats://localhost:4222")
    for subject in subjects:

        async def _handler(msg: str) -> str:
            return msg

        broker.subscriber(subject)(_handler)
    try:
        spec = FastStream(broker).schema.to_specification()
    except Exception:
        return None
    return {
        "provider": "faststream",
        "asyncapi": spec.asyncapi,
        "subject_count": len(subjects),
        "channel_count": len(spec.channels),
        "operation_count": len(spec.operations),
        "subjects": subjects,
    }
