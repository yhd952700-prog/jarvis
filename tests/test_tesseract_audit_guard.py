from src.common.ocr_value import judged_ocr_engine_run, ocr_engine_may_run

BASE = dict(engine="tesseract", language="chi_sim+eng",
            traineddata_source="registry", oem=1, psm=6, dpi=300,
            min_confidence=60)

def test_registered_local_run_allowed():
    assert judged_ocr_engine_run(**BASE) == "run_local"
    assert ocr_engine_may_run(**BASE)

def test_remote_traineddata_and_unregistered_language_refused():
    assert judged_ocr_engine_run(**dict(BASE, traineddata_source="remote_url")) == "refuse_remote_traineddata"
    assert judged_ocr_engine_run(**dict(BASE, language="")) == "refuse_unregistered_language"
    assert judged_ocr_engine_run(**dict(BASE, language="../etc/passwd")) == "refuse_unregistered_language"

def test_modes_and_bounds_refused():
    assert judged_ocr_engine_run(**dict(BASE, oem=9)) == "refuse_unknown_oem"
    assert judged_ocr_engine_run(**dict(BASE, psm=99)) == "refuse_unknown_psm"
    assert judged_ocr_engine_run(**dict(BASE, dpi=10)) == "refuse_dpi_out_of_range"
    assert judged_ocr_engine_run(**dict(BASE, min_confidence=0)) == "refuse_no_confidence_floor"

def test_second_engine_refused():
    assert judged_ocr_engine_run(**dict(BASE, engine="easyocr")) == "refuse_second_engine"

def test_garbage_none():
    assert judged_ocr_engine_run(engine=[], language={}, traineddata_source=None,
                                 oem="1", psm=6.0, dpi=True,
                                 min_confidence="60") is None
    assert not ocr_engine_may_run(**dict(BASE, dpi=True))
