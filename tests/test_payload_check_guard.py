import pytest
from src.common.input_guard import (JsonShapeError, UnsafeTextError, ensure_json_serializable, field_label_from_info, is_unsafe_text, normalize_optional_space_id, normalize_required_text, scan_json_shape, translate_validation_error, trim_for_error, validate_description_field, validate_name_field)

def test_scan_shape_garbage():
    for bad in (b'{}', None, ['{}'], '}]x', ']'*5+'1', '}'+'['*100):
        with pytest.raises(JsonShapeError): scan_json_shape(bad)
    scan_json_shape('{"a":[1,2]}')

def test_ensure_json_strict():
    for bad in (float('nan'), {'x':float('inf')}, dict([(1,'a'),(True,'b')]), {(1,2):'a'}):
        with pytest.raises(JsonShapeError): ensure_json_serializable(bad)
    ensure_json_serializable({'a':[1,'x',None,True]})
    with pytest.raises(JsonShapeError) as e: ensure_json_serializable(object(), field_label=['token'])
    assert 'token' not in str(e.value)

def test_unsafe_text_shapes():
    assert is_unsafe_text('a\x85b') and is_unsafe_text('a\u202eb') and is_unsafe_text(123)
    with pytest.raises(UnsafeTextError): normalize_required_text(['a'],'名称')
    with pytest.raises(ValueError): normalize_required_text('a','名称',min_chars=True)
    with pytest.raises(ValueError): normalize_required_text('a','名称',max_chars=-1)

def test_trim_redacts_and_bounds():
    out=trim_for_error({'token':'abc','approval_id':'x','nested':{'password':'p'},'ok':'v'})
    assert out['token']=='***' and out['approval_id']=='***' and out['nested']['password']=='***' and out['ok']=='v'
    assert trim_for_error('abcdef',max_text=-1).startswith('abcdef') or '…' in trim_for_error('abcdef',max_text=-1)
    assert "['x']" not in str(trim_for_error({('a',):1}))

def test_labels_and_translate_no_leak():
    info=type('I',(),{'title':['x'],'description':None})()
    assert field_label_from_info(info)=='该字段'
    assert 'abc123' not in translate_validation_error('value_error','字段','Value error, token=abc123')
    assert translate_validation_error('value_error','字段','Value error, 名称不能为空')=='名称不能为空'

def test_name_desc_space_shapes():
    with pytest.raises(ValueError): validate_name_field(['evil'],'名称',max_chars=50)
    with pytest.raises(ValueError): validate_description_field({'a':1},'说明',max_chars=50)
    assert validate_name_field(' 项目 ','名称',max_chars=50)=='项目'
    with pytest.raises(ValueError): normalize_optional_space_id('a\x00b')
    with pytest.raises(ValueError): normalize_optional_space_id('a\u202eb')
