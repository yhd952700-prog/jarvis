# proof38 a3m retain面真建替代迁删 2026-12-29
判定标注:真建替代+真迁+真删,判定0;半成品标欠账未推公开CI未验不算还账
旧面 GET /v1/a3m/me/export, GET /v1/a3m/me/usage-policy (deprecated retain,界面真调用)
替代面 GET /v1/me/export, GET /v1/me/usage-policy (a3m.me_router正式面,同handler逻辑export_self/usage_policy,同_require_human闸门)
迁:ui2-workbench+ui2-clean双index,frontend api-client再生,fe29/pages35钉子配套
删:旧两面openapi恰删2路径加2路径967paths不变,deprecated 22->20
守卫proof38先红3后绿3;邻居proof37+fe29+pages35共28passed1skipped(--noconftest标注);ruff F,E9净
盲抽seed20261229抽中旧面/v1/a3m/me/export核openapi/client/ui零残留
历史快照proof5/6/11钉32面已陈旧(proof36删6/proof37撤4后本就对不上)未改写冒充,留后续配套
欠:未推公开/CI终态/全量conftest/Windows/Hughes目检;剩20 deprecated(a2a13/accounts2/auth5)
