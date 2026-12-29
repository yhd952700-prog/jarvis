"""leak-check-g: vendor prefixes, webhook/telegram path tokens,
config/command positional passwords, camel Password labels,
structured secret files (WiFi QR/pgpass/OpenVPN/Tor/ZeroTier),
scan-only gaps (Slack/Discord webhook, proxy URLs, Ably).
All three faces: redact_text, leak_violations, leak_scan.scan_text.
Fake values only."""
from src.common.leak_scan import scan_text
from src.common.redaction import REDACTION_VERSION, contains_secret, leak_violations, redact_text

TOK = "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"
LEAKS = [
    # vendor / token prefixes
    f"client_secret GOCSPX-{TOK} end",
    f"token ATCTT3xFfGN0{TOK} end",
    f"token AKCp{TOK}abcd end",
    f"key phc_{TOK} end",
    f"token EAAA{TOK}abcdefghij end",
    "access_token$production$0123456789abcdef$FakePaypalToken0123456789abcdefghij",
    "session 00DFakeOrgId12345!FakeSalesforceSession0123456789abcdefghij",
    f"access token syt_YWxpY2U_{TOK} end",
    "nsec1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq",
    "edskAbCdEfGhJkMnPqRsTuVwXyZ123456789abcdefghjkmnpqrstuvwxyz end",
    "SABCDEFGHIJKLMNOPQRSTUVWXYZ234567ABCDEFGHIJKLMNOPQRSTUVW",
    "123456-234567-345678-456789-567890-678901-789012-890123",
    f"token v4.local.{TOK}abcdefghij end",
    "vmess://eyJ2IjoiMiIsInBzIjoiZm9vIiwiYWRkIjoiZXhhbXBsZS5jb20iLCJpZCI6IjAxMjM0NTY3LTg5YWItY2RlZi0wMTIzLTQ1Njc4OWFiY2RlZiJ9",
    "cloudflared service install eyJhIjoiMDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWYiLCJ0IjoiMDEyMzQ1Njc4OWFiY2RlZi0wMTIzLTQ1Njc4OWFiY2RlZiIsInMiOiJGYWtlQ2xvdWRmbGFyZVRva2VuMDEyMzQ1Njc4OWFiY2RlZmdoaWoifQ==",
    # webhook / telegram path tokens
    "https://api.telegram.org/bot123456789:AAFakeTelegramToken0123456789abcd/sendMessage",
    "https://open.feishu.cn/open-apis/bot/v2/hook/01234567-89ab-cdef-0123-456789abcdef",
    "https://open.larksuite.com/open-apis/bot/v2/hook/01234567-89ab-cdef-0123-456789abcdef",
    f"https://example.com/webhook/{TOK}",
    "https://hooks.slack" + ".com/services/T0123ABC456/B0123ABC456/"
    + "abcdefghijklmnopqrstuvwx",  # fake fixture, split for gitleaks
    "https://discord.com/api/webhooks/123456789012345678/abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_abc",
    f"xapp-1-A0123ABC456-1234567890123-{TOK}abcd",
    "key: abcdef.ghijkl:FakeAblySecret0123456789abcdefghij",
    # proxy URLs (scan gap; vmess above is all-face)
    "vless://01234567-89ab-cdef-0123-456789abcdef@example.com:443?security=tls#node",
    "trojan://FakeTrojanPass123@example.com:443#node",
    "ss://YWVzLTI1Ni1nY206RmFrZVNoYWRvd3NvY2tzUGFzczEyMw==@example.com:8388#node",
    "hysteria2://FakeHysteriaPass123@example.com:443#node",
    # config / command positional passwords
    "masterauth FakeRedisPass123",
    "sentinel auth-pass FakeRedisPass456",
    "snmp-server community FakeCommunity123 RO",
    "snmp-server user alice grp v3 auth sha FakeAuthPass123 priv aes 128 FakePrivPass456",
    "tacacs-server host 10.0.0.1 key FakeTacacsKey123",
    "ip ospf message-digest-key 1 md5 FakeOspfKey123",
    "key-string FakeEigrpKey123",
    "vrrp 1 authentication text FakeVrrpPass123",
    "set psksecret ENC FakeFortiPsk0123456789abcdefghij",
    "local-user alice password simple FakeHuaweiPass123",
    "rabbitmqctl add_user alice FakeRabbitPass123",
    "mc alias set myminio https://minio.example.com FakeAccessKey123 FakeSecretKey0123456789abcdefghij",
    "etcdctl user add root:FakeEtcdPass123",
    "ipmitool -I lanplus -H 10.0.0.1 -U admin -P FakeIpmiPass123 chassis status",
    "unrar x -pFakeUnrarPass123 archive.rar",
    "openssl enc -aes-256-cbc -in f -out g -k FakeOpensslKeyPass123",
    "SET PASSWORD FOR 'alice'@'%' = PASSWORD('FakeMysqlPass123');",
    f"api token 11{TOK} end",
    f"token {TOK} end",
    "encrypt: FakeConsulEncryptKey0123456789abcdefghij=",
    "CREATE SECRET s (TYPE S3, KEY_ID 'FakeKeyId123', SECRET 'FakeDuckSecret0123456789');",
    "verification code: 123 456",
    # camel / compound labels
    "storePassword=FakePass12345",
    "keyPassword=FakePass67890",
    "DBPassword=FakeZabbixPass123",
    '<add key="ClearTextPassword" value="FakePass12345" />',
    "SecretID: 01234567-" + "89ab-cdef-0123-456789abcdef",  # fake, split for gitleaks
    "rpcpassword=FakeBitcoinRpcPass123",
    "rpcauth=alice:0123456789abcdef0123456789abcdef$0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    f"applicationKey: FakeB2ApplicationKey{TOK}",
    '"PrivKey": "CAASFakeIpfsPrivKey0123456789abcdefghijklmnopqrstuvwx=="',
    '"cborHex":"5820FakeCardanoSkey0123456789abcdefghijklmnopqrstuvwx"',
    "admin.macaroon: 0201036c6e64FakeMacaroonHex0123456789abcdef0123456789abcdef",
    # structured secret files
    "WIFI:T:WPA;S:HomeNet;P:FakeWifiPass123;;",
    "db.example.com:5432:app:alice:FakePass12345",
    "-----BEGIN OpenVPN Static key V1-----\n0123456789abcdef0123456789abcdef\n-----END OpenVPN Static key V1-----",
    "== ed25519v1-secret: type0 ==\nFakeTorOnionSecretKey0123456789abcdefghijklmnopqrstuvwx",
    "0123456789:0:" + "ab" * 64 + ":" + "cd" * 64,
]
SECRETS = [TOK, "FakePass", "FakeRedis", "FakeCommunity", "FakeAuthPass",
           "FakePrivPass", "FakeTacacs", "FakeOspf", "FakeEigrp",
           "FakeVrrp", "FakeForti", "FakeHuawei", "FakeRabbit",
           "FakeSecretKey", "FakeEtcd", "FakeIpmi", "FakeUnrar",
           "FakeOpenssl", "FakeMysql", "FakeConsul", "FakeDuck",
           "FakeZabbix", "FakeBitcoin", "FakeB2", "CAASFake",
           "5820Fake", "0201036c", "FakeWifi", "FakeTelegram",
           "FakePaypal", "FakeSalesforce", "FakeAbly", "FakeTrojan",
           "FakeHysteria", "nsec1qqq", "edsk", "123456-234567",
           "v4.local", "vmess://eyJ", "eyJhIjoi", "01234567-89ab",
           "abcdefghijklmnopqrstuvwx", "abcdefghijklmnopqrstuvwxyzABCD",
           "123 456", "FakeTorOnion", "abababab"]
BENIGN = [
    "password is required to continue",
    "token expired, please sign in again",
    "open https://example.com/docs/webhook/configuration-guide now",
    "open https://example.com/webhook/getting-started now",
    "hasPassword=true",
    "passwordRequired=true",
    "session=active; Path=/",
    "encrypt: enabled for this workspace",
    "verification code is required to continue",
    "the meeting is at 12:30 in room 4",
    "WIFI:T:nopass;S:GuestNet;;",
]


def test_version_bumped():
    assert REDACTION_VERSION == "31"


def test_redact_masks_all():
    for text in LEAKS:
        out = redact_text(text)
        for secret in SECRETS:
            assert secret not in out, (secret, text, out)


def test_violations_flag_all():
    for text in LEAKS:
        assert contains_secret(text), text
        assert leak_violations(text), text


def test_scan_flags_all():
    for text in LEAKS:
        assert scan_text(text), text


def test_benign_untouched():
    for text in BENIGN:
        assert redact_text(text) == text, text
        assert not scan_text(text), text


def test_redacted_output_clean():
    for text in LEAKS:
        out = redact_text(text)
        assert not scan_text(out), (text, out, scan_text(out))
