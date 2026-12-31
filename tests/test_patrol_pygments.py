from src.common.code_highlight import supported_languages, tokenize_code


def test_tokenize_python_chinese_concat_roundtrip():
    code = "# 中文注释\ndef f(x):\n    return '你好' + str(x)\n"
    tokens = tokenize_code(code, "python")
    assert tokens is not None
    assert "".join(text for _kind, text in tokens) == code
    assert ("Token.Keyword", "def") in tokens
    assert ("Token.Comment.Single", "# 中文注释") in tokens
    assert tokenize_code(code, "py") == tokens
    assert "python" in supported_languages()
    assert "javascript" in supported_languages()


def test_tokenize_other_languages():
    js = tokenize_code("const x = 1; // 注释\n", "javascript")
    assert js is not None
    assert "".join(text for _kind, text in js) == "const x = 1; // 注释\n"
    assert tokenize_code("", "python") == ()


def test_fail_closed_bad_input():
    assert tokenize_code("x = 1", "no-such-lang-xyz") is None
    assert tokenize_code("x = 1", " python ") is None
    assert tokenize_code("x = 1", "") is None
    assert tokenize_code("x = 1", None) is None
    assert tokenize_code(None, "python") is None
    assert tokenize_code(123, "python") is None
    assert tokenize_code(b"x = 1", "python") is None
    assert tokenize_code("x" * 200_001, "python") is None
