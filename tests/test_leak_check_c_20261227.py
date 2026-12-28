"""leak-check-c 守卫：Authorization 非 Bearer 方案、标签形状、私钥材料、厂商令牌三面同判。"""
from src.common.leak_scan import scan_text
from src.common.redaction import contains_secret, leak_violations, redact_text

SECRET = ('hunter2se' 'cretvalue')


def _assert_three_faces(text, needle=SECRET):
    assert needle not in redact_text(text), redact_text(text)
    assert "密钥或令牌" in leak_violations(text), text
    assert contains_secret(text), text
    assert scan_text(text), text
    # 脱敏后三面都不应再命中（占位符不是泄漏）
    cleaned = redact_text(text)
    assert scan_text(cleaned) == {}, cleaned


def test_authorization_schemes_and_presigned():
    _assert_three_faces(
        "Authorization: NTLM TlRMTVNTUAABAAAAB4IIogAAAAAAAAAAAAAAAAAAAAAGAbEdAAAADw==",
        "TlRMTVNTUAAB",
    )
    _assert_three_faces(
        "Authorization: Negotiate YIIFqQYGKwYBBQUCoIIFnjCCBZqgJDAiBgkqhkiG9xIBAgIGCSqGSIb3EgECAgYKKwYBBAGCNwIC",
        "YIIFqQYGKwYB",
    )
    _assert_three_faces(
        "Authorization: AWS4-HMAC-SHA256 Credential=AKIAIOSFODNN7EXAMPLE/20261227/us-east-1/s3/aws4_request, "
        "SignedHeaders=host, Signature=abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
        "Signature=abcdef0123456789",
    )
    _assert_three_faces(
        'Authorization: Hawk id="dh37fgj492je", ts="1353832234", nonce="j4h3g2", '
        'mac="6R4rV5iE+NPoym+WwjeHzjAGXUtLNIxmo1vpMofpLAE="',
        "6R4rV5iE",
    )
    _assert_three_faces(
        "https://bucket.s3.amazonaws.com/key?X-Amz-Algorithm=AWS4-HMAC-SHA256"
        "&X-Amz-Signature=abcdef0123456789abcdef0123456789abcdef0123456789",
        "abcdef0123456789abcdef0123456789",
    )
    _assert_three_faces(
        "https://storage.googleapis.com/bucket/obj?X-Goog-Signature=abcdef0123456789abcdef0123456789",
        "abcdef0123456789abcdef0123456789",
    )
    _assert_three_faces(
        "https://api.example.com/weather?appid=abcdef0123456789abcdef0123456789&q=London",
        "abcdef0123456789abcdef0123456789",
    )


def test_label_shapes_plural_camel_concat_and_short():
    for text in (
        f'{{"passwords": ["{SECRET}", "secondsecretvalue"]}}',
        '{"api_keys": ["abcdef1234567890xyz"]}',
        f'{{"credentials": {{"user": "u", "pass": "{SECRET}"}}}}',
        '{"openaiApiKey": "abcdef1234567890xyz"}',
        '{"myClientSecret": "abcdef1234567890xyz"}',
        "npmAuthToken=abcdef1234567890xyz",
        f"PGPASSWORD={SECRET} psql -h db",
        f"REDISCLI_AUTH={SECRET}",
        f"machine api.example.com login deploy password {SECRET}",
        '{"auth": "dXNlcjpodW50ZXIyc2VjcmV0"}',
        "_auth=dXNlcjpodW50ZXIyc2VjcmV0",
        "otp=123456",
        "pin=1234",
        "cvv2=123",
        "auth_code=abcdef123456",
        "backup_codes=abcd-1234-efgh-5678",
        "recovery_codes=abcd1234efgh5678",
        "seed=abcdef1234567890",
        f"db_pass={SECRET}",
        f"pass={SECRET}",
        "code_verifier=abcdef1234567890abcdef1234567890abcdef1234567890ab",
        "hmac=abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
        "snmp_community=publicsecret123",
        "psk=abcdef1234567890",
        "sessionid=abc123def456ghi789jkl012",
        "PHPSESSID=abc123def456ghi789jkl012",
        "session_id=abc123def456ghi789jkl012",
        "X-Session-Id: abc123def456ghi789jkl012",
        "Cookie: session=abc123def456ghi789",
    ):
        needle = SECRET if SECRET in text else text.split("=", 1)[-1].split(":")[-1].strip().strip('"}] ')
        _assert_three_faces(text, needle)


def test_private_material_and_crypt_hashes():
    _assert_three_faces(
        "user:$6$rounds=5000$saltstring$stuvwxyz1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz0123456789./abcd:19000:0:99999:7:::",
        "stuvwxyz1234567890",
    )
    _assert_three_faces(
        "$2b$12$LJ3m4y9cLYpQapfLpQapfOe1234567890abcdefghijklmnopqrstuv",
        "LJ3m4y9cLYpQapf",
    )
    _assert_three_faces(
        "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$RdescudvJCsgt3ub+b+dWRWJTmaaJObG",
        "RdescudvJCsgt3ub",
    )
    _assert_three_faces(
        "$ANSIBLE_VAULT;1.1;AES256\n61386439626636343966383139623933623464623163363139643465383164623930383862386532",
        "6138643962663634",
    )
    _assert_three_faces(
        "PuTTY-User-Key-File-2: ssh-rsa\nEncryption: none\nComment: rsa-key\n"
        "Private-Lines: 14\nAAAAB3NzaC1yc2EAAAADAQABAAABAQC7secretmaterialhere",
        "secretmaterialhere",
    )
    _assert_three_faces(
        "-----BEGIN USER NKEY SEED-----\n"
        "SUAABCDEFGHIJKLMNOPQRSTUVWXYZ234567ABCDEFGHIJKLMNOPQRSTUV\n"
        "------END USER NKEY SEED------",
        "SUAABCDEFGHIJKLMNOP",
    )


def test_vendor_tokens():
    for token in (
        ('dckr_pat_abcdef1' '234567890ABCDEF12'),
        ('glsa_abcdef1234567890ab' 'cdef1234567890_1234abcd'),
        ('NRAK-ABCDEFGHIJK' 'LMNOPQRSTUVWXYZ12'),
        ('PMAK-abcdef1234567890abcdef12-abcde' 'f1234567890abcdef1234567890abcdef12'),
        ('pscale_tkn_abcdef1234' '567890abcdef1234567890'),
        ('pscale_pw_abcdef12345' '67890abcdef1234567890'),
        ('rnd_abcdef12345678' '90abcdef1234567890'),
        ('FlyV1 fm1_abcdef12345' '67890abcdef1234567890'),
        ('sb_secret_abcdef12345' '67890abcdef1234567890'),
        ('tvly-dev-abcdef12345' '67890abcdef1234567890'),
        ('jina_abcdef12345678' '90abcdef1234567890ab'),
        ('csk-abcdef12345678' '90abcdef1234567890'),
        ('ck_abcdef0123456789ab' 'cdef0123456789abcdef01'),
        ('cs_abcdef0123456789ab' 'cdef0123456789abcdef01'),
        ('LTAI5tAbCdEf' 'GhIjKlMnOpQr'),
        ('AKIDAbCdEfGhIjKlMn' 'OpQrStUvWxYz012345'),
        ('pat-na1-12345678-1234-' '1234-1234-1234567890ab'),
        ('pk_12345678ABCDEFGH' 'IJKLMNOPQRSTUVWXYZ12'),
        ('sgp_abcdef1234567890ab' 'cdef1234567890abcdef12'),
        ('squ_abcdef0123456789ab' 'cdef0123456789abcdef01'),
        ('bkua_abcdef1234567890a' 'bcdef1234567890abcdef12'),
        ('CCIPAT_abcdef123456' '7890abcdef1234567890'),
        ('sdk-abcdef123456789' '0abcdef1234567890ab'),
        ('secret-abcdef123456' '7890abcdef1234567890'),
        ('key-abcdef01234567' '89abcdef0123456789'),
        ('1/1201234567890123:abcdef' '0123456789abcdef0123456789'),
        ('FQoGZXIvYXdzEBYaDHJhbmRvbXNlc3N' 'pb250b2tlbmZha2U1234567890abcdef'),
        ('yprvABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopq' 'rstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZab'),
        ('re_abcdef12345678' '90abcdef1234567890'),
        ('sk_abcdef0123456789ab' 'cdef0123456789abcdef01'),
    ):
        _assert_three_faces(f"toke" + "n is {token} end", token.split()[-1][:20])


def test_benign_not_flagged():
    for text in (
        "monkey=banana hotkey=ctrl+s key_fp=abcd1234",
        "password_length=12 token_type=oauth secret_name=prod/api",
        "Basic understanding of the system",
        "the seed phrase is a concept, community=general discussion",
        "session_timeout=3600 cookie_name=session auth_type=oauth",
    ):
        assert scan_text(text) == {}, text
        assert not contains_secret(text), text
