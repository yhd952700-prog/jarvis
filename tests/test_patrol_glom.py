from src.common.nested_extract import extract_path, extract_many

DATA = {"员工": [{"名字": "小明", "技能": ["写代码", "画图"]}, {"名字": "小红", "技能": ["翻译"]}], "空间": {"名": "总部"}}

def test_path_and_star():
    assert extract_path(DATA, "空间.名") == "总部"
    assert extract_path(DATA, "员工.*.名字") == ["小明", "小红"]

def test_many_and_default():
    assert extract_many(DATA, {"names": "员工.*.名字", "space": "空间.名"}) == {"names": ["小明", "小红"], "space": "总部"}
    assert extract_path(DATA, "不存在.深", default="默认") == "默认"

def test_fail_closed():
    assert extract_path(DATA, "") is None
    assert extract_path(DATA, "员工.99.名字") is None
    assert extract_many(DATA, "不是字典") is None
    assert extract_many(DATA, {"x": 123}) is None
