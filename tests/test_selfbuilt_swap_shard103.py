"""shard103: TSA verify/extfile temp files via atomic_write sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/audit/trusted_timestamp.py"
def test_verify_temp_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    for bad in ("tok.write_bytes(token_der)", "dataf.write_bytes(data)",
                "ca.write_bytes(ca_cert_pem)",
                "untrusted.write_bytes(untrusted_cert_pem)",
                "extfile.write_text("):
        assert bad not in text
def test_verify_temp_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    for good in ("atomic_write_bytes(tok, token_der)",
                 "atomic_write_bytes(dataf, data)",
                 "atomic_write_bytes(ca, ca_cert_pem)",
                 "atomic_write_bytes(untrusted, untrusted_cert_pem)",
                 "atomic_write_text(",
                 "from src.common.atomic_write import atomic_write_bytes, atomic_write_text"):
        assert good in text
