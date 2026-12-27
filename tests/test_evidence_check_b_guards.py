"""evidence-check-b guards: security/evidence fail-closed shapes."""
import pytest

from src.common.hash_chain import canonical_bytes
from src.security.evidence.adapter import ManifestEvidenceAdapter
from src.security.evidence.factory import get_timestamp_provider
from src.security.evidence.errors import AdapterError, EvidenceUnknownProviderError
from src.security.evidence.interfaces import (
    EvidenceBundle, SignatureToken, EvidenceTimestampToken, EvidenceVerificationResult,
    artifact_digest,
)
from src.security.evidence.verifier import EvidenceVerifier

DIGEST = "a" * 64


def _bundle(**kw):
    manifest = {"a": 1}
    return EvidenceBundle(
        manifest=manifest,
        artifact_digest=artifact_digest(canonical_bytes(manifest)),
        timestamp=EvidenceTimestampToken(
            source="local", alg="A", ts="2026-01-01T00:00:00Z",
            digest=DIGEST, token="t", self_attested=kw.get("sa", False)),
        signature=SignatureToken(alg="A", source="s", token="t"))


class _FalseString:
    def verify(self, data, token, anchor=None):
        return "false"

    def sign(self, data):
        return SignatureToken(alg="A", source="s", token="t")


def test_false_string_never_verifies():
    fake = _FalseString()
    assert EvidenceVerifier(fake, fake).verify_bundle(_bundle()).ok is False
    assert ManifestEvidenceAdapter(fake, fake).open(_bundle())[1] is False


def test_missing_self_attested_reads_self_attested():
    tok = EvidenceTimestampToken.from_dict({
        "source": "local", "alg": "A", "ts": "2026-01-01T00:00:00Z",
        "digest": DIGEST, "token": "t"})
    assert tok.self_attested is True
    tok2 = EvidenceTimestampToken.from_dict({
        "source": "local", "alg": "A", "ts": "2026-01-01T00:00:00Z",
        "digest": DIGEST, "token": "t", "self_attested": "false"})
    assert tok2.self_attested is True


def test_garbage_shapes_refused_not_crash():
    with pytest.raises(ValueError):
        EvidenceBundle.from_dict({"manifest": ["x"],
                                  "artifact_digest": 123,
                                  "timestamp": "bare",
                                  "signature": "bare"})
    with pytest.raises(ValueError):
        EvidenceBundle.deserialize(b"[1,2]")
    with pytest.raises(ValueError):
        SignatureToken.from_dict({"alg": ["A"], "source": {"x": 1},
                                  "token": 123})
    assert EvidenceVerificationResult(ok="false").ok is False
    assert EvidenceVerificationResult(ok=True, failures=["x"]).ok is False


def test_garbage_bundle_fail_closed():
    fake = _FalseString()
    assert EvidenceVerifier(fake).verify_bundle({"x": 1}).ok is False
    assert ManifestEvidenceAdapter(fake).open({"x": 1}) == (b"", False)
    with pytest.raises(AdapterError):
        ManifestEvidenceAdapter(fake).seal(b"[1,2]")


def test_factory_and_local_shape_judgement():
    with pytest.raises(EvidenceUnknownProviderError):
        get_timestamp_provider(["local"])
    from src.security.evidence.local_provider import (
        LocalRfc3161LikeProvider)
    from src.security.evidence.errors import KeyLifecycleError
    provider = LocalRfc3161LikeProvider()
    tok = provider.timestamp(b"hello")
    assert provider.verify(b"hello", tok) is True
    assert provider.verify("hello", tok) is False
    tok.ts = ["2026"]  # mutated post-construction
    assert provider.verify(b"hello", tok) is False
    with pytest.raises(KeyLifecycleError):
        provider.load(["pem"])
