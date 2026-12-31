# proof40 a2a/settings retain面真建替代迁删 2026-12-29
判定标注:真建替代+真迁+真删,判定0;半成品标欠账未推公开CI未验不算还账
旧面 GET /v1/a2a/settings, PUT /v1/a2a/settings (deprecated retain,界面真调用)
替代面 GET /v1/me/settings, PUT /v1/me/settings (a2a.settings_router正式面,同handler get_settings/put_settings,同_principal+_require_human闸门)
迁:ui2-workbench+ui2-clean双index,frontend api-client再生,fe21/fe29/fe30/pages35钉子配套,proof37/38/39总数配套
删:旧两面openapi恰换2路径,deprecated 18->16;openapi块手移(tools-venv fastapi版本不符再生失败如实标,CI终态核)
欠:未推公开/CI终态/全量conftest/Windows/Hughes目检;剩16 deprecated(a2a11/auth5)
