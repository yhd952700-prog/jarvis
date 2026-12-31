"""Guard: exact_str membership must accept dict_keys (CI 52920303145).

image_format.probe_image passed FORMAT_MEDIA_TYPES.keys() into
allowed_formats_judged -> exact_str_member; dict_keys was not an
accepted exact container, so every known format read as unknown
and valid images raised ValueError (v3mm OCR authority 6 FAILED,
barcode decode 6 FAILED in the same run).
"""
from src.common.policy_value import exact_str_items, exact_str_member
from src.common.vision_value import allowed_formats_judged


def test_dict_keys_membership():
    known = {"PNG": "image/png", "JPEG": "image/jpeg"}
    assert exact_str_items(known.keys()) == ("PNG", "JPEG")
    assert exact_str_member("PNG", known.keys())
    assert not exact_str_member("GIF", known.keys())


def test_allowed_formats_with_dict_keys_known():
    allowed, unknown = allowed_formats_judged(
        {"PNG", "JPEG"}, {"PNG": 1, "JPEG": 2, "GIF": 3}.keys())
    assert allowed == frozenset({"PNG", "JPEG"})
    assert unknown == []


def test_garbage_containers_still_empty():
    assert exact_str_items("PNG") == ()
    assert exact_str_items(None) == ()
    assert exact_str_items(123) == ()
