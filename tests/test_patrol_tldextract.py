from src.common.domain_suffix import domain_parts


def test_public_suffix_split():
    assert domain_parts("https://forums.bbc.co.uk/news") == {
        "subdomain": "forums",
        "domain": "bbc",
        "suffix": "co.uk",
        "registered_domain": "bbc.co.uk",
    }
    assert domain_parts("www.google.com")["registered_domain"] == "google.com"
    assert domain_parts("sub.example.com.cn")["suffix"] == "com.cn"


def test_no_suffix_no_registered_domain():
    parts = domain_parts("localhost")
    assert parts is not None
    assert parts["suffix"] == ""
    assert parts["registered_domain"] == ""


def test_fail_closed():
    assert domain_parts("") is None
    assert domain_parts(None) is None
    assert domain_parts("has space.com") is None
    assert domain_parts("x" * 10_000) is None
