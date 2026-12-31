import random
import pytest
from src.common.airtable_value import airtable_text_or_raise, airtable_optional_text
from src.common.billing_value import reconcile_metering_cap
from src.common.backoff_value import jittered_delay, positive_jitter_delay
from src.common.chat_value import judged_message_branch
from src.common.crm_value import crm_text_or_raise
from src.common.enterprise_value import ent_text
from src.common.event_value import judged_agui_event
from src.common.ingest_value import judged_parse_tier, parse_tier_may_run
from src.common.microsoft_value import ms_text_or_raise
from src.common.outcome_value import judged_outcome_close
from src.common.radar_value import ingest_shape_error
from src.common.search_value import judged_typo_expansion
from src.common.snapshot_value import clean_backup_list_row
from src.common.tag_value import tags_or_empty
from src.common.template_value import render_judged_template
from src.common.vector_value import timeout_or_default, judged_vector_index

class EvilStr(str):
    def __eq__(s,o): raise RuntimeError('eq')
    def __hash__(s): raise RuntimeError('hash')
    def __bool__(s): raise RuntimeError('bool')
    def strip(s,*a,**k): raise RuntimeError('strip')
    def __len__(s): raise RuntimeError('len')
    def __contains__(s,o): raise RuntimeError('contains')
class EvilDict(dict):
    def get(s,*a,**k): raise RuntimeError('get')

def test_evil_four_param_faces_fail_closed():
    e=EvilStr('x')
    with pytest.raises(ValueError): airtable_text_or_raise(e,'what')
    with pytest.raises(ValueError): crm_text_or_raise(e,'what')
    with pytest.raises(ValueError): ent_text(e,'what')
    with pytest.raises(ValueError): ms_text_or_raise(e,'what')
    assert reconcile_metering_cap(e,False,10,1,True,False)['capped'] is True
    assert jittered_delay(1.0,0.5,rng=e)==1.0
    assert positive_jitter_delay(1.0,0.5,rng=e)==1.0
    assert judged_message_branch(e,role='user',message_id='a',parent_id='a',preserve_original=True,run_in_progress=False,branch_count=0) is None
    assert judged_agui_event(e,run_open=True,terminal_seen=False) is None
    assert judged_parse_tier(e,'web',False,True) is None
    assert judged_outcome_close(e,'v','def','ev','done') is None
    assert ingest_shape_error(space_id=e,kind=None,label=None,values=None,intervals=None,file_path=None,favorable=None)
    assert judged_typo_expansion(e,typo_tolerance_enabled=True) is None
    assert clean_backup_list_row(EvilDict(),fallback_id='b1',has_data_snapshot=True,path='/x')['backup_id']=='b1'
    assert tags_or_empty(['a'],containers=e)==[]
    assert render_judged_template(e,{'a':'b'}) is None
    assert timeout_or_default(e,2.0,0.0,5.0)==2.0
    assert judged_vector_index(e,metric='l2',dimension=4,trained=True,space_filter_pinned=True) is None

def test_benign_retained():
    assert airtable_text_or_raise(' x ','what')=='x'
    assert airtable_optional_text(None,'what')==''
    assert crm_text_or_raise(' x ','what')=='x'
    assert ent_text(' x ','what')=='x'
    assert ms_text_or_raise(' x ','what')=='x'
    assert reconcile_metering_cap(False,False,10,5,True,False)=={'capped':False,'warning':False,'usage_ratio':0.5,'cost_complete':True}
    assert 0.5 <= jittered_delay(1.0,0.5,rng=random.Random(1)) <= 1.5
    assert judged_parse_tier('flash','web',False,True)=='flash'
    assert parse_tier_may_run('flash','web',False,True) is True
    assert tags_or_empty(['a','b'])==['a','b']
    assert timeout_or_default('3',2.0,0.0,5.0)==3.0
    assert render_judged_template('hi {a}',{'a':'b'})=='hi b'
