from src.common.yaml_edit import edit_yaml_mapping_value

SRC = (
    "# top comment\n"
    "server: # inline\n"
    "  host: localhost # keep me\n"
    "  port: 8080\n"
    "name: 'quoted'\n"
)


def test_edit_preserves_comments_and_quotes():
    out = edit_yaml_mapping_value(SRC, ("server", "port"), 9090)
    assert out is not None
    assert "# top comment" in out and "# keep me" in out
    assert "port: 9090" in out and "name: 'quoted'" in out
    out2 = edit_yaml_mapping_value(SRC, ("newkey",), True)
    assert out2 is not None and "newkey: true" in out2


def test_edit_fail_closed():
    # Upstream silently degrades !!python/object to a plain list;
    # custom tags must never ride through a config edit.
    assert edit_yaml_mapping_value(
        "x: !!python/object/apply:os.system ['echo']\n", ("x",), 1) is None
    assert edit_yaml_mapping_value("x: !mytag hello\n", ("x",), 1) is None
    assert edit_yaml_mapping_value("a: 1\na: 2\n", ("a",), 3) is None
    assert edit_yaml_mapping_value("- 1\n- 2\n", ("a",), 3) is None
    assert edit_yaml_mapping_value("", ("a",), 3) is None
    assert edit_yaml_mapping_value(SRC, ("missing", "deep"), 3) is None
    assert edit_yaml_mapping_value(SRC, ("server", "host", "deep"), 3) is None
    assert edit_yaml_mapping_value(SRC, (), 3) is None
    assert edit_yaml_mapping_value(SRC, ("server",), float("inf")) is None
    assert edit_yaml_mapping_value(SRC, ("server",), object()) is None
    assert edit_yaml_mapping_value(None, ("a",), 3) is None
    assert edit_yaml_mapping_value(SRC, None, 3) is None
