"""leak-check-f guards: encoded/spaced labels, split token, command
passwords, seed/backup space labels, scan evasion/vendor gaps.

Fake values only. Three faces must agree: redact_text masks,
leak_violations flags, leak_scan.scan_text hits.
"""
from src.common.leak_scan import scan_text
from src.common.redaction import leak_violations, redact_text

V = "FakeSecretValue12345"
TOK = "abcdefghijklmnopqrstuvwxyz0123456789"


def _all_faces(text, secret=V):
    assert secret not in redact_text(text), text
    assert leak_violations(text), text
    assert scan_text(text), text


def test_encoded_leading_label():
    for text in (
        f"&#112;assword={V}",
        f"%70assword={V}",
        f"\\u0070assword={V}",
        '{"\\u0070assword": "' + V + '"}',
        f"&#x70;assword={V}",
    ):
        _all_faces(text)
    # benign entity / percent prose untouched
    assert redact_text("&#112;aragraph text") == "&#112;aragraph text"
    assert not leak_violations("100% coverage achieved")
    assert not scan_text("100% coverage achieved")


def test_spaced_label():
    _all_faces(f"p a s s w o r d = {V}")
    _all_faces(f"t o k e n = {V}")
    assert redact_text("p a s s the salt please") == "p a s s the salt please"
    assert not scan_text("p a s s the salt please")


def test_scan_evasion_labels():
    # redaction already folded these; export gate must not wave them.
    for text in (
        f"p\u0430ssword={V}",          # homoglyph
        f"password&#61;{V}",           # entity separator
        f"passw\u0301ord={V}",         # combining mark
        f"pass\u202eword={V}",         # bidi control
    ):
        _all_faces(text)


def test_split_sk_token():
    for text in (f"key s,k-{TOK}", f"key s(k-{TOK}", f"key s.k-{TOK}"):
        _all_faces(text, secret=TOK)


def test_command_passwords():
    for text in (
        f"sshpass -p {V} ssh user@host",
        f"sshpass -p{V} ssh user@host",
        f"curl -u admin:{V} https://example.com",
        f"curl --user admin:{V} https://example.com",
        f"mysql -u root -p{V} -e 'select 1'",
        f"docker login -u user -p {V}",
        f"redis-cli -a {V} ping",
        f"mongosh -u admin -p {V} db",
        f"htpasswd -b /etc/.htpasswd user {V}",
    ):
        _all_faces(text)
    # prompt / stdin / no-password forms stay benign
    for text in (
        "mysql -u root -p -e 'select 1'",
        "docker login -u user --password-stdin",
        "curl -u admin https://example.com",
    ):
        assert not leak_violations(text), text
        assert not scan_text(text), text


def test_seed_backup_space_labels():
    seed = "legal winner thank year wave sausage worth useful legal winner"
    _all_faces(f"seed phrase: {seed} thank yellow", secret="sausage")
    _all_faces("backup codes: 1234-5678 9012-3456", secret="9012-3456")
    assert not leak_violations("backup codes: none")
    assert not scan_text("backup codes: none")


def test_scan_vendor_and_material_gaps():
    for text in (
        "xai-" + TOK + "ABCD",
        "gsk_" + TOK + "ABCD",
        "r8_" + TOK + "ABCD",
        "da" + "pi0123456789abcdef0123456789abcdef",
        "ya" + "29.AHES6ZRn" + TOK,
        "untrusted comment: minisign secret key\nRW" + "RTY1234567890" + TOK[:26],
        "5Kb8" + "kLf9zgWQnogidDA76MzPL6TsZZY36hWXMssSzNydYXYB9KF",
    ):
        assert scan_text(text), text
        assert leak_violations(text), text
        assert TOK not in redact_text(text), text
    assert "5Kb8kLf9" not in redact_text(
        "5Kb8" + "kLf9zgWQnogidDA76MzPL6TsZZY36hWXMssSzNydYXYB9KF")
