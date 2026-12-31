from src.common.unit_convert import convert_unit, parse_quantity


def test_convert_mass_length_volume():
    assert abs(convert_unit(2.5, "kilogram", "pound") - 5.511556554621939) < 1e-9
    assert abs(convert_unit(1, "mile", "kilometer") - 1.609344) < 1e-12
    assert convert_unit(3.5, "liter", "milliliter") == 3500.0


def test_temperature_and_parse():
    assert abs(convert_unit(100, "degC", "degF") - 212.0) < 1e-9
    assert parse_quantity("500 gram", "kilogram") == 0.5


def test_fail_closed():
    assert convert_unit(1, "kilogram", "meter") is None
    assert convert_unit("不是数字", "kilogram", "gram") is None
    assert convert_unit(1, "", "gram") is None
    assert parse_quantity("没有单位的胡话", "kilogram") is None
    assert parse_quantity(123, "kilogram") is None
