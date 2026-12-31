import pytest
from typing import Annotated
from src.common.input_guard import (JsonShapeError, body_model_from_field,
    ensure_json_serializable, field_label_from_info, normalize_required_text,
    scan_json_shape, translate_validation_error, trim_for_error)

def test_scan_mismatched_brackets_refused():
    for bad in ('{"a":]', '[1,2}', '{"a":[1,2}]'):
        with pytest.raises(JsonShapeError): scan_json_shape(bad)
    scan_json_shape('{"a":[1,{"b":2}]}')

def test_trim_secret_unsafe_huge_echo_refused():
    assert 'abcdef' not in str(trim_for_error(['token: abcdef']))
    assert 'abcdef' not in str(trim_for_error('api_key=abcdef'))
    assert '\x00' not in str(trim_for_error('a\x00b'))
    assert len(str(trim_for_error(10**500))) < 120
    assert trim_for_error(float('nan')) == '…'
    out = trim_for_error({1: 'a', 2: 'b'})
    assert len(out) == 2

def test_body_model_uniontype_annotated_unwrapped():
    class M: model_fields = {}
    class F:
        class field_info: annotation = M | None
    assert body_model_from_field(F()) is M
    class F2:
        class field_info: annotation = Annotated[M, 'x']
    assert body_model_from_field(F2()) is M

def test_field_label_and_value_error_cleaned():
    class I: title = '坏\x00标签' * 40; description = None
    label = field_label_from_info(I())
    assert '\x00' not in label and len(label) <= 64
    assert '\x00' not in translate_validation_error('value_error', 'x', 'Value error, 坏\x00消息')

def test_dag_shared_subobject_not_circular_and_bounds():
    shared = {'a': 1}
    ensure_json_serializable({'x': shared, 'y': shared})
    cyclic = {}; cyclic['self'] = cyclic
    with pytest.raises(JsonShapeError): ensure_json_serializable(cyclic)
    with pytest.raises(ValueError): normalize_required_text('abc', 'x', min_chars=5, max_chars=2)
