from src.common.error_detail import safe_error_message


class _E(Exception):
    pass


def test_safe_business_message_passes():
    assert safe_error_message(_E("文档不存在或无权访问"), "not_found") == "文档不存在或无权访问"
    assert safe_error_message(_E("标题不能为空"), "invalid_request") == "标题不能为空"


def test_stack_trace_rejected():
    raw = 'Traceback (most recent call last):\n  File "/home/x/a.py", line 1'
    assert safe_error_message(_E(raw), "knowledge_error") == "知识库操作失败"


def test_path_and_sql_rejected():
    assert safe_error_message(_E("/home/hatch/data/db.sqlite locked"), "storage_unavailable") == "存储暂时不可用"
    assert safe_error_message(_E("SELECT * FROM t WHERE id=1"), "knowledge_error") == "知识库操作失败"


def test_long_and_unknown_code_fallback():
    assert safe_error_message(_E("文" * 201), "conflict") == "操作冲突，请刷新后重试"
    assert safe_error_message(_E("a/b"), "nope") == "服务内部错误"
