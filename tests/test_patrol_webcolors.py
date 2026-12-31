from src.common.css_color import css_color_info


def test_css_color_name_hex_rgb_agree():
    by_name = css_color_info("rebeccapurple")
    assert by_name == {
        "name": "rebeccapurple",
        "hex": "#663399",
        "rgb": (102, 51, 153),
        "rgb_percent": ("40%", "20%", "60%"),
    }
    assert css_color_info("#663399") == by_name
    assert css_color_info("#639") == by_name
    assert css_color_info((102, 51, 153)) == by_name
    assert css_color_info([255, 0, 0])["name"] == "red"


def test_css_color_unnamed_hex_keeps_name_none():
    info = css_color_info("#010203")
    assert info is not None
    assert info["name"] is None
    assert info["hex"] == "#010203"
    assert info["rgb"] == (1, 2, 3)


def test_css_color_fail_closed():
    assert css_color_info("") is None
    assert css_color_info("transparent") is None
    assert css_color_info(" RED") is None
    assert css_color_info("chucknorris") is None
    assert css_color_info("663399") is None
    assert css_color_info("#66339900") is None
    assert css_color_info("#gggggg") is None
    assert css_color_info((256, 0, 0)) is None
    assert css_color_info((-1, 0, 0)) is None
    assert css_color_info((True, 0, 0)) is None
    assert css_color_info((255, 0)) is None
    assert css_color_info(None) is None
    assert css_color_info(0x663399) is None
    assert css_color_info(b"red") is None
