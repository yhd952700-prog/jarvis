import pytest
from src.ai.llm_support import _shorten_text
from src.ai.orchestration import build_brief, build_synthesis_brief
from src.ai.goal_task_graph import TaskNode, GraphTaskStatus
from src.integrations.wordpress_adapter import WordPressAdapter, WPPost, WPPage
from src.integrations.confluence_adapter import ConfluenceSearchResult

def test_shorten_no_repr_and_limit_judged():
    assert _shorten_text({"a":1}) == ""
    assert _shorten_text(["hello"]) == ""
    assert _shorten_text(123) == ""
    for bad in (-1, 0, True, "x"):
        with pytest.raises((TypeError, ValueError)):
            _shorten_text("hello world long text", bad)

def test_orchestration_excerpt_no_repr():
    dep = TaskNode(id="t2", description="d", status=GraphTaskStatus.COMPLETED, result={"secret":1})
    task = TaskNode(id="t1", description="d")
    task.description = {"x":1}  # tampered stock row, read face judged
    task.depends_on=["t2"]
    brief = build_brief({"t2":dep}, task, handover={"from_name":["A"],"error":{"e":1}})
    assert "secret" not in brief and "{'x'" not in brief and "['A']" not in brief
    synth = build_synthesis_brief(["goal"], [dep])
    assert "secret" not in synth and "['goal']" not in synth

def test_wordpress_excerpt_shapes():
    a = WordPressAdapter.__new__(WordPressAdapter)
    p = a._parse_post({"id":1,"title":"bare","content":"c","excerpt":"bare excerpt"})
    assert p.title=="bare" and p.excerpt=="bare excerpt"
    p2 = a._parse_post({"id":"x","title":{"rendered":["T"]},"excerpt":{"rendered":{"a":1}},"sticky":"false","categories":"news","tags":[1,"2",True],"author":"7"})
    assert p2.title=="" and p2.excerpt=="" and p2.sticky is False
    assert p2.categories==[] and p2.tags==[1] and p2.id==0 and p2.author_id==0
    assert "approval_id" not in str(a._parse_post({"id":1,"approval_id":"A","excerpt":"e"}).extra)
    assert WPPost(id=1,title=["t"],excerpt={"a":1},sticky="false").excerpt==""
    assert WPPage(id=1,title="t",excerpt=["e"]).excerpt==""

def test_confluence_search_result_shapes():
    r = ConfluenceSearchResult(content=None,title=["t"],excerpt={"a":1},url=["u"],extra={"approval_id":"A"})
    assert r.title=="" and r.excerpt=="" and r.url=="" and "approval_id" not in str(r.extra)

def test_excerpt_value_authority():
    from src.common.excerpt_value import excerpt_text, rendered_text, shorten_excerpt
    assert excerpt_text({"a":1})==""
    assert excerpt_text("abcdef", 3)=="abc"
    assert rendered_text("bare")=="bare"
    assert rendered_text({"rendered":"r","raw":"x"})=="r"
    assert rendered_text({"rendered":["r"],"raw":"x"})=="x"
    assert shorten_excerpt({"a":1}, 10)==""
