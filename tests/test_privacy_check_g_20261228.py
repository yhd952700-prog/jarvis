from src.common.privacy_value import (has_plaintext_key_field, judged_hex64,
    judged_record, judged_space_id, judged_spent_map)

def test_identity_one_spelling():
    assert judged_space_id('ａｌｉｃｅ') == 'alice'
    assert judged_space_id('аlice') is None
    assert judged_space_id('café') == 'café'
    assert judged_space_id('空间甲') == '空间甲'
    for x in ('null','none','global_legacy','__unassigned__','role:admin','principal:alice'):
        assert judged_space_id(x) is None, x

def test_plaintext_variants():
    for k in ('secret2','password1','api_key_v2','token_value','密钥','私钥','令牌','凭证','パスワード','비밀번호'):
        assert has_plaintext_key_field({k:'x'}), k
    assert not has_plaintext_key_field({'author':'x','key_id':'k1'})

def test_record_and_spent():
    assert judged_record({'space_id':'s','v':-0.0})['v'] == 0.0
    assert str(judged_record({'space_id':'s','v':-0.0})['v']) == '0.0'
    assert judged_record({'space_id':'s','ａ':1,'a':2}) is None
    assert judged_spent_map({'alice':5,'alice\u00a0':5},100)=={'alice':10.0}
    assert judged_hex64('ａ'*64)=='a'*64
