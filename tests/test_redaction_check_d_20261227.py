"""redaction-check-d guards: homoglyph/invisible/encoded labels, YAML block."""
from common.redaction import leak_violations, redact_secrets, redact_text

V = "Sup3rSecretValue99"


def _assert_blocked(text):
    assert V not in redact_text(text), text
    assert leak_violations(text), text
    assert not leak_violations(redact_text(text)), text


def test_homoglyph_labels():
    _assert_blocked(f"p\u0430ssword={V}")       # Cyrillic a
    _assert_blocked(f"api_k\u0435y={V}")        # Cyrillic e
    _assert_blocked(f"t\u03bfken={V}")          # Greek omicron
    _assert_blocked(f"s\u0435cret={V}")


def test_invisible_insertion_labels():
    _assert_blocked(f"pass\u0301word={V}")      # combining acute
    _assert_blocked(f"pass\U000e0061word={V}")  # tag char
    _assert_blocked(f"pass\ufe00word={V}")      # variation selector
    _assert_blocked(f"pass\U000e0100word={V}")  # VS supplement
    _assert_blocked(f"pass\u2028word={V}")      # line separator
    _assert_blocked(f"pass\u202eword={V}")      # bidi override


def test_encoded_labels_and_separators():
    _assert_blocked(f"pass%77ord={V}")
    _assert_blocked(f"pass&#119;ord={V}")
    _assert_blocked(f"password&#61;{V}")
    _assert_blocked(r'"pass\u0077ord": "' + V + '"')
    _assert_blocked(r"pass\x77ord=" + V)


def test_yaml_block_scalar_and_pass_word():
    out = redact_text(f"password: |\n  {V}\nnext: ok")
    assert V not in out and "next: ok" in out
    assert leak_violations(f"password: |\n  {V}\nnext: ok")
    out = redact_text(f"api_key: >-\n  {V}\n  more-secret\nfoo: bar")
    assert V not in out and "more-secret" not in out and "foo: bar" in out
    _assert_blocked(f"pass word={V}")


def test_struct_homoglyph_key():
    out = redact_secrets({"p\u0430ssword": V, "note": "ok"})
    assert V not in str(out.values())


def test_legit_preserved():
    for text in ("привет мир", "café résumé", "emoji ❤️ done",
                 "file%20name.txt", "&#169; copyright",
                 "password is incorrect", "pass the word=hello"):
        assert redact_text(text) == text, text
        assert not leak_violations(text), text
