"""redaction-check-g: separator-split labels, command passwords, CN labels,
new credential labels, fo1_/PGP MESSAGE, environ bracket assignment.
Fake values only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.redaction import REDACTION_VERSION, leak_violations, redact_text

S = "FakeSecretValue123"


def _assert_redacted(text, secret=S):
    out = redact_text(text)
    assert secret not in out, (text, out)
    assert leak_violations(text), text
    assert leak_violations(out) == [], (text, out, leak_violations(out))


def test_separator_split_labels():
    for text in (
        f"p.a.s.s.w.o.r.d={S}",
        f"p-a-s-s-w-o-r-d={S}",
        f"p_a_s_s_w_o_r_d={S}",
        f"t.o.k.e.n: {S}",
        f"s-e-c-r-e-t={S}",
    ):
        _assert_redacted(text)


def test_command_passwords():
    for text in (
        f"gpg --batch --passphrase {S} -c file",
        f"gpg --passphrase={S} -c file",
        f"zip -P {S} out.zip file",
        f"zip -P{S} out.zip file",
        f"7z a -p{S} out.7z file",
        f"rar a -p{S} out.rar file",
        f"openssl enc -pass pass:{S} -in f",
        f"ConvertTo-SecureString -String '{S}' -AsPlainText -Force",
    ):
        _assert_redacted(text)


def test_environ_bracket_assignment():
    _assert_redacted(f'os.environ["MY_PASSWORD"] = "{S}"')
    _assert_redacted(f"environ['API_TOKEN']='{S}'")
    _assert_redacted(f'process.env.MY_SECRET = "{S}"')


def test_new_credential_labels():
    for text in (
        f"passcode={S}",
        f"https://example.com/login?passcode={S}",
        f"activation_code={S}",
        f"password_salt={S}",
        f"keytab={S}",
        f"SAMLResponse={S}",
        f"seed_hex={'ab12' * 16}",
    ):
        _assert_redacted(text, secret=S if S in text else "ab12" * 16)


def test_chinese_labels_and_spaced():
    for text in (
        f"助记词：{S}",
        f"恢复短语：{S}",
        f"授权码：{S}",
        f"密 码：{S}",
        f"密 钥：{S}",
        "验 证 码：123456",
    ):
        _assert_redacted(text, secret=S if S in text else "123456")


def test_vendor_and_block_material():
    _assert_redacted("fo1_" + "Ab1_-" * 12, secret="Ab1_-" * 12)
    _assert_redacted(
        "-----BEGIN PGP MESSAGE-----\n" + "Ab1+" * 20
        + "\n-----END PGP MESSAGE-----",
        secret="Ab1+" * 20,
    )


def test_benign_preserved_and_version():
    assert REDACTION_VERSION == "27"
    for text in (
        "the p-a-s-s-w-o-r-d spelling game is fun",
        "password is incorrect, try again",
        "zip -r out.zip file",
        "7z a out.7z file",
        "gpg --batch -c file",
        "ConvertTo-SecureString reads from a prompt",
        "助记词是钱包恢复方式，不要告诉任何人",
        "密 码 学是研究加密的学科",
        "activation code field is required",
        "fo1 is a short code",
    ):
        assert redact_text(text) == text, (text, redact_text(text))
        assert leak_violations(text) == [], (text, leak_violations(text))


def test_scan_gate_same_shapes():
    from common.leak_scan import scan_text, total_hits

    for text in (
        f"p.a.s.s.w.o.r.d={S}",
        f"gpg --batch --passphrase {S} -c file",
        f"zip -P {S} out.zip file",
        f"7z a -p{S} out.7z file",
        f"passcode={S}",
        f"助记词：{S}",
        f"密 码：{S}",
        "fo1_" + "Ab1_-" * 12,
        "-----BEGIN PGP MESSAGE-----\n" + "Ab1+" * 20,
        f'os.environ["MY_PASSWORD"] = "{S}"',
    ):
        assert total_hits(scan_text(text)) > 0, text
    for text in (
        "the p-a-s-s-w-o-r-d spelling game is fun",
        "zip -r out.zip file",
        "助记词是钱包恢复方式，不要告诉任何人",
    ):
        assert total_hits(scan_text(text)) == 0, (text, scan_text(text))
