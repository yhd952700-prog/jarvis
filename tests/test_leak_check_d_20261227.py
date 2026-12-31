"""leak-check-d：未知 Authorization 方案/URL 路径键/连接串标签/哈希材料/集群厂商令牌/三面一致。"""
from src.common.leak_scan import scan_text
from src.common.redaction import leak_violations, redact_text

S = "abcdef1234567890XYZabc1234567890"


def _all_leak(text, core=S[:16]):
    assert core not in redact_text(text), redact_text(text)
    assert leak_violations(text), text
    assert scan_text(text), text


def test_unknown_authorization_schemes():
    for scheme in ("SSWS", "JWT", "CustomScheme", "HOBA", "Mutual"):
        _all_leak(f"Authorization: {scheme} {S}")
    _all_leak(f"Authorization: vapid t={S}, k=BNabcdef1234567890")
    _all_leak(f'Authorization: Signature keyId="test",signature="{S}"')
    _all_leak(f"Proxy-Authorization: SSWS 00{S}")


def test_url_path_and_query_keys():
    for url in (
        f"https://eth-mainnet.g.alchemy.com/v2/{S}",
        f"https://mainnet.infura.io/v3/{S}",
        f"https://example.quiknode.pro/{S}/",
        f"https://rpc.ankr.com/eth/{S}",
        f"https://eth-mainnet.blastapi.io/{S}",
        f"https://nd-123-456-789.p2pify.com/{S}",
        f"https://eth.getblock.io/{S}/mainnet/",
        f"https://eth-mainnet.nodereal.io/v1/{S}",
        f"https://ethereum.blockpi.network/v1/rpc/{S}",
        f"https://mainnet.gateway.tenderly.co/{S}",
        f"https://1.rpc.thirdweb.com/{S}",
        f"https://site1.moralis-nodes.com/eth/{S}",
        f"https://lb.drpc.org/ogrpc?network=ethereum&dkey={S}",
        "https://logs-01.loggly.com/inputs/"
        "123e4567-e89b-12d3-a456-426614174000/tag/http/",
        f"https://{S}@o123456.ingest.sentry.io/1234567",
    ):
        core = "123e4567" if "loggly" in url else S[:16]
        _all_leak(url, core)


def test_connection_string_and_labels():
    _all_leak(f"Endpoint=sb://t.servicebus.windows.net/;SharedAccessKeyName=Root;SharedAccessKey={S}=")
    _all_leak("[Peer]\nPresharedKey = YAnz5TF+lXXJte14tji3zlMNq+hd2rYUIgJBgB3fBmk=", "YAnz5TF")
    _all_leak(f'{{"private_key_id":"{S}"}}')
    _all_leak("client-key-data: LS0tLS1CRUdJTiBQUklWQVRFIEtFWS0tLS0t", "LS0tLS1CRUdJ")
    _all_leak("userPassword:: e1NTSEF9YWJjZGVmMTIzNDU2Nzg5MA==", "e1NTSEF9")
    _all_leak(f"requirepass {S}")
    _all_leak(f"ldapsearch -D cn=admin -w {S}")
    _all_leak(f"X-Session: {S}")
    _all_leak(f"x-honeycomb-team: {S[:22]}")
    _all_leak(f"Unseal Key 1: {S}")
    _all_leak("OKX_PASSPHRASE=MyPassphrase123!", "MyPassphrase123")
    _all_leak(f"DefaultEndpointsProtocol=https;AccountName=t;AccountKey={S}==")
    _all_leak("[Interface]\nPrivateKey = YAnz5TF+lXXJte14tji3zlMNq+hd2rYUIgJBgB3fBmk=", "YAnz5TF")
    _all_leak(f"Driver={{SQL Server}};Uid=sa;Pwd={S};")


def test_hash_and_key_material():
    _all_leak("administrator:500:aad3b435b51404eeaad3b435b51404ee:"
              "31d6cfe0d16ae931b73c59d7e0c089c0:::", "31d6cfe0")
    _all_leak("root:*2470C0C06DEE42FD1618BB99005ADCA2EC9D1E19", "2470C0C0")
    _all_leak("md5" + "a1" * 16, "a1a1a1a1")
    _all_leak("admin:$apr1$hfT7jp2q$AbCdEfGhIjKlMnOpQrStUv", "AbCdEfGh")
    _all_leak("admin:{SHA}W6ph5Mm5Pz8GgiULbPgzG37mj9g=", "W6ph5Mm5")
    _all_leak('set root-authentication encrypted-password "$9$AbCdEfGhIjKlMnOpQrStUv"', "AbCdEfGh")
    _all_leak("set password ENC AbCdEfGhIjKlMnOpQrStUvWxYz0123456789", "AbCdEfGh")
    _all_leak("username admin password 7 0822455D0A16", "0822455D")
    _all_leak("untrusted comment: minisign secret key\n"
              "RWRTY0IhHh6K6J7K8L9M0N1O2P3Q4R5S6T7U8V9W0X1Y2Z3a4b5c6d7e8f9g0h1", "RWRTY0Ih")
    _all_leak("---- BEGIN SSH2 ENCRYPTED PRIVATE KEY ----\n"
              f"{S}\n---- END SSH2 ENCRYPTED PRIVATE KEY ----")


def test_cluster_and_vendor_tokens():
    _all_leak("SWMTKN-1-49nj1awuw2v2b1p1h4v2k3j4h5g6f7d8s9a0q1w2e3r4t5y6u7i8o9p0",
              "49nj1awu")
    _all_leak("kubeadm join 10.0.0.1:6443 --token abcdef.0123456789abcdef",
              "0123456789abcdef")
    _all_leak("K10" + "ab" * 32 + "::server:" + S, "abababab")
    _all_leak(f"token-abc12:{S}")
    _all_leak(f"sha256~{S}")
    _all_leak(f"oy2{S}")
    _all_leak(f"cio{S}")
    _all_leak(f"rubygems{S}")
    _all_leak(f"atlasv1.{S}")
    _all_leak(f"pul-{S}")
    _all_leak(f"00{S}-_abc1234567890")
    _all_leak(f"sk_{S}")
    _all_leak(f"secret-test-{S}=")
    _all_leak(f"dyn_{S}")


def test_benign_not_flagged():
    for text in (
        "Authorization: required for access",
        "Basic understanding of the problem",
        "password is incorrect",
        "SharedAccessKeyName=RootManageSharedAccessKey",
        "https://eth-mainnet.g.alchemy.com/v2/",
        "sha256:abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        "token-abc12:short",
        "passphrase=configured",
        "monkey=banana hotkey=ctrl-k",
    ):
        assert not leak_violations(text), (text, leak_violations(text))
        assert not scan_text(text), (text, scan_text(text))
