# LEAK-CHECK-G 20261228

Scope: leak residual new shapes; leak a-f, redaction a-i (v28),
pii a-h, scan a-c judged not redo. Probe temp-only fake values.
24 opponents mockery stays on until it flips to awe at how hard
Jarvis is checked (Hughes order).

## Defects (probe-proven, three faces unless noted)
1. Vendor/protocol prefixes leaked: GOCSPX-, ATCTT3xFfGN0, AKCp,
   phc_, EAAA (40+), PayPal access_token$production$, Salesforce
   00D...!..., Matrix syt_, Nostr nsec1, Tezos edsk/spsk/p2sk,
   Stellar S seed (56), BitLocker grouped recovery key, PASETO
   v*.local/public, vmess://, Cloudflare tunnel eyJhIjoi single
   segment.
2. Webhook/Telegram path tokens: /bot<id>:<token> glued prefix
   missed by \b; Feishu/Lark hook UUID; generic /(webhook|hook)/
   token; Slack/Discord webhook + Slack xapp + Ably key were
   scan-only gaps. Proxy URLs vless/trojan/ss/hysteria2/tuic were
   scan/violations gaps.
3. Config/command positional passwords: Redis masterauth and
   sentinel auth-pass, SNMP community and v3 auth/priv, TACACS
   key, OSPF message-digest-key, key-string, VRRP authentication
   text, FortiGate psksecret ENC, Huawei password simple/cipher,
   rabbitmqctl add_user, mc alias set, etcdctl user add user:pass,
   ipmitool -P, unrar -p, openssl enc -k, MySQL SET PASSWORD =
   PASSWORD('...'), space token label, Consul/Nomad encrypt base64,
   DuckDB SECRET '...', grouped verification code 123 456.
4. Camel/compound labels: storePassword/keyPassword/DBPassword,
   ClearTextPassword XML value attr, SecretID, rpcpassword/rpcauth,
   applicationKey, PrivKey, cborHex, macaroon. hasPassword stays.
5. Structured secret files: WiFi QR P: segment, .pgpass line,
   OpenVPN static key block, Tor onion secret body, ZeroTier
   identity.secret. Scan placeholder-tail rule no longer flags
   ***REDACTED***/next-path-segment; scan value_group falls back
   to first non-empty group (multi-alternative rules were skipped).

## Fix
Sole authority src/common/redaction.py, REDACTION_VERSION 28->29;
leak_scan.py independent mirrored rules. Guard
tests/test_leak_check_g_20261228.py red4 -> green6.
Deployment: rescan old logs at v29. Stock bad rows not deleted.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
