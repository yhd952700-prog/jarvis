from src.common.language_detect import detect_language, detect_languages


def test_detects_major_languages():
    cases = {
        "zh": "今天天气很好，我们一起去公园散步，顺便买一些水果和蔬菜回家做晚饭。",
        "en": "The weather is nice today, so we will walk in the park and buy fruit.",
        "ja": "今日は天気が良いので、公園を散歩して、夕食のために果物を買います。",
        "ko": "오늘은 날씨가 좋아서 공원을 산책하고 저녁 식사를 위해 과일을 살 것입니다.",
        "vi": "Hôm nay thời tiết rất đẹp, chúng tôi sẽ đi dạo trong công viên.",
        "th": "วันนี้อากาศดีมาก เราจะเดินเล่นในสวนสาธารณะและซื้อผลไม้",
        "es": "Hoy hace muy buen tiempo, así que pasearemos por el parque.",
        "fr": "Il fait très beau aujourd'hui, alors nous nous promènerons dans le parc.",
        "de": "Heute ist das Wetter sehr schön, also werden wir im Park spazieren.",
        "ru": "Сегодня очень хорошая погода, поэтому мы прогуляемся в парке.",
    }
    for expected, text in cases.items():
        result = detect_language(text)
        assert result is not None
        lang, prob = result
        assert lang == expected, (expected, result)
        assert 0.5 < prob <= 1.0


def test_traditional_chinese_is_chinese():
    result = detect_language(
        "今天天氣很好，我們一起去公園散步，順便買一些水果和蔬菜回家做晚飯。"
    )
    assert result is not None and result[0] == "zh"


def test_ranked_candidates():
    ranked = detect_languages(
        "The weather is nice today, so we will walk in the park and buy fruit.",
        limit=3,
    )
    assert ranked is not None and len(ranked) == 3
    assert ranked[0][0] == "en"
    probs = [p for _, p in ranked]
    assert probs == sorted(probs, reverse=True)
    assert all(0.0 <= p <= 1.0 for p in probs)
    assert sum(probs) <= 1.0


def test_fail_closed():
    assert detect_language(None) is None
    assert detect_language(123) is None
    assert detect_language("") is None
    assert detect_language("   \n\t ") is None
    assert detect_language("12345 !!! ???") is None
    assert detect_language("a" * 100001) is None
    assert detect_languages("hello world this is english", limit=0) is None
    assert detect_languages("hello world this is english", limit=True) is None
    assert detect_languages("hello world this is english", limit="3") is None
    assert detect_languages("hello world this is english", limit=11) is None
