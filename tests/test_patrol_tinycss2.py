from src.common.css_parse import parse_declarations, parse_stylesheet


def test_declarations_important_and_custom_property():
    assert parse_declarations(
        "color: #fff; width: 44px !important; --ctl: 44px"
    ) == [
        {"name": "color", "value": "#fff", "important": False},
        {"name": "width", "value": "44px", "important": True},
        {"name": "--ctl", "value": "44px", "important": False},
    ]
    assert parse_declarations("") == []


def test_stylesheet_qualified_at_and_nested():
    rules = parse_stylesheet(
        ".a { color: red; margin: 0 auto }"
        "@media (min-width: 641px) { .b { width: 44px } }"
        '@import "base.css";'
        "@font-face { font-family: X; src: url(x.woff2) }"
    )
    assert rules[0] == {
        "kind": "qualified",
        "selector": ".a",
        "declarations": [
            {"name": "color", "value": "red", "important": False},
            {"name": "margin", "value": "0 auto", "important": False},
        ],
    }
    assert rules[1]["kind"] == "at"
    assert rules[1]["at_keyword"] == "media"
    assert rules[1]["prelude"] == "(min-width: 641px)"
    assert rules[1]["rules"][0]["selector"] == ".b"
    assert rules[2]["at_keyword"] == "import"
    assert rules[2]["declarations"] == []
    assert rules[3]["declarations"][0]["name"] == "font-family"


def test_fail_closed_on_garbage():
    assert parse_declarations("color red") is None
    assert parse_declarations(None) is None
    assert parse_declarations(44) is None
    assert parse_stylesheet(".a { color red }") is None
    assert parse_stylesheet(None) is None
    assert parse_stylesheet("}") is None
