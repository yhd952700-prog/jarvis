"""堆栈暴露统一脱敏守卫（CodeQL py/stack-trace-exposure 161 条口径）。

5xx 中央 handler 早已掩码；本守卫钉住剩余缺口：4xx ``detail=str(exc)``、
dict 直返错误字段、``technical_detail`` 折叠详情，三处共用 display.py
唯一脱敏口径，领域中文校验文案不被吃掉。
"""
from src.gateway.display import (
    contains_exception_leak,
    public_error_text,
    scrub_technical_detail,
    task_error_copy,
    user_facing_detail,
)

LEAKS = [
    "Traceback (most recent call last):\n  File \"x.py\", line 1, in f",
    "no such table: users",
    "UNIQUE constraint failed: bots.id",
    "sqlite3.OperationalError: database is locked",
    "SELECT id FROM bots WHERE space_id=1",
    "postgres://user:pass@host/db connect failed",
    "api_key=sk-1234567890abcdef invalid",
    "Authorization: Bearer abcdefgh12345678",
    "失败：/home/hatch/data/jarvis.db 不可写",
]


def test_leak_samples_detected_and_masked():
    for raw in LEAKS:
        assert contains_exception_leak(raw), raw
        out = public_error_text(raw, 400)
        assert "Traceback" not in out and "sk-" not in out
        assert "no such table" not in out and "SELECT" not in out
        assert "/home/" not in out


def test_user_facing_detail_masks_4xx_exception_text():
    out = user_facing_detail("no such column: bots.space_id", 400)
    assert "no such column" not in out
    body = user_facing_detail(
        {"code": "x", "message": "UNIQUE constraint failed: bots.id",
         "error": "Traceback (most recent call last): boom",
         "technical_detail": 'File "/home/hatch/src/a.py", line 9, in f\nValueError: bad'},
        409,
    )
    assert body["code"] == "x"
    assert "UNIQUE" not in body["message"]
    assert "Traceback" not in body["error"]
    assert "/home/" not in body["technical_detail"]
    assert "ValueError: bad" in body["technical_detail"]


def test_domain_copy_preserved():
    assert public_error_text("技能不存在，请刷新后重试。", 404) == "技能不存在，请刷新后重试。"
    assert user_facing_detail("名称不能为空", 400) == "名称不能为空"


def test_scrub_technical_detail_strips_stack_and_secrets():
    raw = (
        "Traceback (most recent call last):\n"
        '  File "/home/hatch/src/a.py", line 9, in f\n'
        "    raise ValueError('x')\n"
        "ValueError: token=abc12345678 at /home/hatch/data.db"
    )
    out = scrub_technical_detail(raw)
    assert "Traceback" not in out and "File \"" not in out
    assert "abc12345678" not in out and "/home/" not in out
    assert "ValueError" in out


def test_task_error_copy_technical_detail_scrubbed():
    copy = task_error_copy("timeout 30s token=abc12345678 /home/hatch/x.db")
    assert "abc12345678" not in copy["technical_detail"]
    assert "/home/" not in copy["technical_detail"]
    assert copy["message"]
