"""ci48 判定负缓存契约：只缓存短良性文本的负结果，秘密不入缓存。

背景（CI run 52556674611）：判定委托链对同一短文本反复全量扫描，
add_gap 单次约 21 万函数调用，bounded-store 类测试（10000 次循环）
单测 261s、网关冷启动 >90-180s。负缓存后同口径调用数降约 80 倍。
本测试锁死：结果不变、秘密不被缓存保留、evil 子类不走缓存。
"""
from src.common.grant_value import _SPLIT_SECRET_NEGATIVE_CACHE, _split_secret
from src.common.redaction import _LEAK_CLEAN_CACHE, contains_secret, leak_violations
from src.common.session_value import _SECRET_NEGATIVE_CACHE, secret_shaped_text

SECRET = "sk-" + "a" * 40


def test_negative_results_cached_secret_never_retained():
    benign = "ci48 benign label text"
    assert secret_shaped_text(benign) is False
    assert benign in _SECRET_NEGATIVE_CACHE
    assert secret_shaped_text(SECRET) is True
    assert SECRET not in _SECRET_NEGATIVE_CACHE

    assert _split_secret(benign) is False
    assert benign in _SPLIT_SECRET_NEGATIVE_CACHE
    assert _split_secret("sk- " + "a" * 40) is True
    assert "sk- " + "a" * 40 not in _SPLIT_SECRET_NEGATIVE_CACHE

    assert leak_violations(benign) == []
    assert benign in _LEAK_CLEAN_CACHE
    assert contains_secret(SECRET) is True
    assert SECRET not in _LEAK_CLEAN_CACHE


def test_evil_str_subclass_never_cached_or_trusted():
    class EvilStr(str):
        pass

    benign = EvilStr("ci48 evil benign")
    assert secret_shaped_text(benign) is False
    assert benign not in _SECRET_NEGATIVE_CACHE
    assert leak_violations(EvilStr(SECRET)) != []


def test_long_text_not_cached():
    long_benign = "word " * 100
    assert secret_shaped_text(long_benign) is False
    assert long_benign not in _SECRET_NEGATIVE_CACHE
