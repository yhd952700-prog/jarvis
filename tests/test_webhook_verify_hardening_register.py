"""未挂载适配器 webhook 验签硬化登记（sup-gates，2026-12-17）。

已挂载的 Slack 已硬化：验签遇 None / bytes / 非 ASCII 签名返回 False
而不是抛 TypeError（tests/test_fullaccept_stability.py）。其余 11 个
带 ``verify_webhook*`` 的适配器目前未挂载到网关路由，同类模式未硬化：
实测（2026-12-17）None / bytes / 非 ASCII 签名全部抛
TypeError/AttributeError。挂载任何一个之前必须先按 Slack 模式硬化
（isinstance 守卫 + 按字节 compare_digest），否则畸形签名头就是 500。

本文件只登记、不改产品代码：正例/错签用普通断言锁定现行正确行为；
畸形输入用 strict xfail 登记缺陷——产品线修好后 XPASS(strict) 会变红，
提醒删掉 xfail 把登记转为正式断言。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import time

import pytest

BODY = '{"x":1}'
SECRET = "shh"


def _cfg():
    from src.integrations.base_adapter import AuthType, IntegrationConfig

    return IntegrationConfig(
        name="probe",
        base_url="https://example.invalid",
        auth_type=AuthType.BEARER_TOKEN,
        api_key=SECRET,
        client_secret=SECRET,
        webhook_secret=SECRET,
        password=SECRET,
    )


def _hex(message: bytes) -> str:
    return hmac.new(SECRET.encode(), message, hashlib.sha256).hexdigest()


def _cases():
    """(name, verify(sig)->bool, good_sig) for the 11 unmounted adapters."""
    ts = str(int(time.time()))
    plain = _hex(BODY.encode())
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.brevo_adapter import BrevoAdapter
    from src.integrations.dropbox_adapter import DropboxAdapter
    from src.integrations.figma_adapter import FigmaAdapter
    from src.integrations.hubspot_adapter import HubSpotAdapter
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.pagerduty_adapter import PagerDutyAdapter
    from src.integrations.shopify_adapter import ShopifyAdapter
    from src.integrations.stripe_adapter import StripeAdapter
    from src.integrations.trello_adapter import TrelloAdapter

    return [
        ("airtable", lambda s: AirtableAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("asana", lambda s: AsanaAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("brevo", lambda s: BrevoAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("dropbox", lambda s: DropboxAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("figma", lambda s: FigmaAdapter(_cfg()).verify_webhook(BODY, ts, s, SECRET),
         _hex(f"{ts}\n{BODY}".encode())),
        ("hubspot", lambda s: HubSpotAdapter(_cfg()).verify_webhook_signature(BODY, s, ts),
         _hex(f"{ts}{BODY}".encode())),
        ("linear", lambda s: LinearAdapter(_cfg()).verify_webhook(BODY, s, SECRET), plain),
        ("pagerduty", lambda s: PagerDutyAdapter(_cfg()).verify_webhook(BODY, s, SECRET),
         f"v1={plain}"),
        ("shopify", lambda s: ShopifyAdapter(_cfg()).verify_webhook(BODY.encode(), s),
         base64.b64encode(
             hmac.new(SECRET.encode(), BODY.encode(), hashlib.sha256).digest()
         ).decode()),
        ("stripe", lambda s: StripeAdapter(_cfg()).verify_webhook(BODY, s, SECRET),
         f"t={ts},v1={_hex(f'{ts}.{BODY}'.encode())}"),
        ("trello", lambda s: TrelloAdapter(_cfg()).verify_webhook_signature(
            BODY, s, "https://cb"),
         base64.b64encode(
             hmac.new(SECRET.encode(), (BODY + "https://cb").encode(),
                      hashlib.sha1).digest()
         ).decode()),
    ]


CASES = _cases()
IDS = [name for name, _, _ in CASES]


@pytest.mark.parametrize("name,verify,good", CASES, ids=IDS)
def test_unmounted_adapter_webhook_good_and_wrong_signature(name, verify, good):
    assert verify(good) is True, name
    assert verify("deadbeef") is False, name


@pytest.mark.xfail(
    strict=True,
    reason="登记缺陷：未挂载适配器验签遇 None/bytes/非ASCII 签名抛异常而非 "
           "False（Slack 已硬化模式未推广）；挂载前须修复，修好后删 xfail",
)
@pytest.mark.parametrize("name,verify,good", CASES, ids=IDS)
def test_unmounted_adapter_webhook_malformed_signature_rejected_not_raised(
    name, verify, good
):
    assert verify(None) is False, name
    assert verify(good.encode()) is False, name
    assert verify("sïg") is False, name
