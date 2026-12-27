import pytest
from src.knowledge.documents import KnowledgeScope, _hit_text, _redact_metadata, scoped_document_id
from src.knowledge.models import PlatformAccount, PlatformMessage, PlatformType
from src.knowledge.service import PlatformService

def test_scope_flags_and_owners():
    s=KnowledgeScope(principal="alice",owners="alice",include_unowned="false",owns_legacy="false",unowned_writes="false")
    assert s.covers("") is False and s.may_delete("") is False
    assert s.covers("ali") is False and s.write_owner=="alice"
    s2=KnowledgeScope(principal=["alice"],owners=(["alice"],),space_id=["s1"])
    assert s2.covers("['alice']") is False and s2.covers_space("['s1']") is False

def test_scoped_id_container_rejected():
    with pytest.raises(ValueError): scoped_document_id(["alice"],"doc")
    with pytest.raises(ValueError): scoped_document_id("alice","doc",space_id={"x":1})

def test_hit_and_metadata_clean():
    assert _hit_text({"text":["secret"],"context_header":{"token":"x"},"pages":[True,2]})==""
    assert _hit_text({"text":"body","pages":[2,3]})=="[第 2-3 页]\nbody"
    out=_redact_metadata({"text":["a"],"token":"abc","approval_id":"z","nested":{"token":"y","ok":1}})
    assert "token" not in out and "approval_id" not in out and out["nested"]=={"ok":1} and "text" not in out

def test_platform_models_judged():
    with pytest.raises(ValueError): PlatformAccount(platform="banana",account_id="a")
    with pytest.raises(ValueError): PlatformAccount(platform="whatsapp",account_id=["a"])
    a=PlatformAccount(platform="whatsapp",account_id=" wa ",status="active",metadata={"token":"x","ok":1})
    assert a.platform is PlatformType.WHATSAPP and a.account_id=="wa" and a.metadata=={"ok":1}
    with pytest.raises(ValueError): PlatformMessage(platform="whatsapp",message_id="m",direction="banana",content="hi")

def test_platform_service_no_fake_sent():
    ps=PlatformService(provider_name="mock")
    with pytest.raises(ValueError): ps.connect_account("whatsapp",["wa"])
    ps.connect_account("whatsapp","wa-1")
    out=ps.send_message("whatsapp","wa-1","hi")
    assert out["sent"] is False and out["mock"] is True
    with pytest.raises(ValueError): ps.send_message("whatsapp","missing","hi")
    with pytest.raises(ValueError): ps.send_message("whatsapp","wa-1","  ")
    with pytest.raises(ValueError): ps.receive_message("whatsapp",["a"],"c","hi")
