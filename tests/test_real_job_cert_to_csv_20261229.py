import csv, datetime, hashlib, json
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from src.documents.cert_job import export_cert_csv

def make_cert(path, cn, sans, der=False):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "示例公司")])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(1001)
            .not_valid_before(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc))
            .not_valid_after(datetime.datetime(2027, 1, 1, tzinfo=datetime.timezone.utc))
            .add_extension(x509.SubjectAlternativeName(
                [x509.DNSName(s) for s in sans]), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None),
                           critical=True)
            .sign(key, hashes.SHA256()))
    if der:
        path.write_bytes(cert.public_bytes(serialization.Encoding.DER))
    else:
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key

def test_cert_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    key = make_cert(src / "a.pem", "example.com", ["example.com", "www.example.com"])
    make_cert(src / "b.der", "中文.example", ["cn.example"], der=True)
    (src / "bad.pem").write_bytes(b"not a cert")
    (src / "key.pem").write_bytes(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "证书清单.csv"
    m = export_cert_csv(src, out)
    assert m["converted"] == 2 and m["certificates"] == 2
    assert m["failed"] == 2 and m["skipped"] == 1
    text = out.read_text(encoding="utf-8")
    assert "PRIVATE KEY" not in text
    rows = list(csv.DictReader(text.splitlines()))
    assert rows[0]["source"] == "a.pem" and "example.com" in rows[0]["subject"]
    assert rows[0]["sans"] == "example.com;www.example.com"
    assert rows[0]["serial"] == "3e9"
    assert rows[0]["not_after"].startswith("2027-01-01")
    assert rows[0]["is_ca"] == "false"
    assert rows[1]["source"] == "b.der"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["certificates"] == 2

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_cert_csv(src, out); assert False
        except ValueError:
            pass
