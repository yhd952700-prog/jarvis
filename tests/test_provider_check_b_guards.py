"""provider-check B residual guards 20261226."""
import pytest
from src.ai.model_discovery import _parse_models, _auth_headers, fetch_model_list
from src.ai.model_config import vendor_for, mask_secret, normalize_api_key, ApiKeyFormatError

def test_parse_models_no_repr():
    assert _parse_models('openai', {'data':[{'id':['x']},{'id':123},{'id':'ok-model'}]}) == ['ok-model']

def test_auth_headers_no_repr_key():
    h=_auth_headers('openai',['sk-x'])
    assert 'sk-x' not in str(h)

def test_vendor_no_repr():
    assert vendor_for(['openai'], ['http://x']) == 'unknown'
    assert vendor_for('openai','https://api.deepseek.com/v1') == 'deepseek'

def test_normalize_key_no_repr():
    with pytest.raises(ApiKeyFormatError):
        normalize_api_key(['sk-x'])
    assert normalize_api_key(' sk-x ') == 'sk-x'

def test_mask_non_str():
    assert mask_secret(['sk-123456789']) is None

def test_fetch_garbage_no_crash():
    r=fetch_model_list('openai', base_url=['https://x'], api_key=['sk-x'], timeout='x')
    assert r['ok'] is False
