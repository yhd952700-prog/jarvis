from src.common.prompt_value import prompt_mapping, prompt_single_line, prompt_text, prompt_tools

class EvilStr(str):
    def strip(self, *a): raise RuntimeError("strip")
    def split(self, *a): raise RuntimeError("split")

def test_evil_str_hooks_do_not_run():
    assert prompt_text(EvilStr("hi")) == ""
    assert prompt_single_line(EvilStr("a b")) == ""
    assert prompt_text("café ★") == "café ★"

def test_invisible_controls_stripped():
    assert prompt_text("a\u202eb\u200bc\ufeffd\ud800e") == "abcde"
    assert prompt_text("a\nb\tc") == "a\nb\tc"
    assert prompt_single_line("a\u202e b") == "a b"

def test_evil_containers_fail_closed():
    class EvilTool:
        @property
        def name(self): raise RuntimeError("name")
    class EvilList(list):
        def __iter__(self): raise RuntimeError("iter")
    assert prompt_tools(EvilList()) == []
    assert prompt_tools([EvilTool()]) == []
    assert prompt_mapping({"used": True}) == {"used": True}
    assert prompt_mapping(EvilList()) == {}

def test_tools_bounded_and_named():
    tool = type("T", (), {"name": "x"})()
    assert len(prompt_tools([tool] * 5000)) == 1000
    assert prompt_tools([type("T", (), {"name": "  "})()]) == []
