# proof39 accounts retain面真建替代迁删 2026-12-29
判定标注:真建替代+真迁+真删,判定0;半成品标欠账未推公开CI未验不算还账
旧面 GET /v1/accounts/{principal}, GET /v1/accounts/{principal}/usage (deprecated retain,界面零调用)
替代面 GET /v1/owner/members/{principal}, GET /v1/owner/members/{principal}/usage (owner_router正式面,同handler get_account/account_usage,同require_account_principal+require_visible闸门)
迁:frontend api-client再生;双index本就零调用核实
删:旧两面+owner_data旧router整删+main挂载删,openapi恰换2路径,deprecated 20->18
守卫proof39先红3后绿3;邻居proof37+38共9passed(--noconftest标注);ruff F,E9净
盲抽seed20261229抽中旧面/v1/accounts/{principal}核openapi/client/ui/src零残留
欠:未推公开/CI终态/全量conftest/Windows/Hughes目检;剩18 deprecated(a2a13/auth5)
