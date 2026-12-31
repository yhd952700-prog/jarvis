"""shard102: TSA mint temp files via atomic_write_bytes sole authority."""
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src/kernels/audit/trusted_timestamp.py"
def test_mint_temp_not_direct_write():
    text = SRC.read_text(encoding="utf-8")
    for bad in ("q.write_bytes(query_der)", "cert.write_bytes(signer_cert_pem)",
                "key.write_bytes(signer_key_pem)", "chain.write_bytes(chain_cert_pem)"):
        assert bad not in text
def test_mint_temp_uses_atomic_authority():
    text = SRC.read_text(encoding="utf-8")
    for good in ("atomic_write_bytes(q, query_der)",
                 "atomic_write_bytes(cert, signer_cert_pem)",
                 "atomic_write_bytes(key, signer_key_pem)",
                 "atomic_write_bytes(chain, chain_cert_pem)"):
        assert good in text
