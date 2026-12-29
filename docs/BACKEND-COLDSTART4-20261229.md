# 冷启动下一刀 2026-12-29（线3第四刀）
认账：真代码改动加隔离真测，非判定；真切换未做，不算还账。成熟代码：既有FastAPI/uvicorn+jsonschema（MIT，唯一校验权威不变）加Python标准importtime/PEP562，只移导入时机，不自研校验器/加载器。
根因：dual_engine包根急切导入client/protocol/computer/supervisor，protocol顶层import jsonschema；网关启动经src.common.bool_value拖入bool_value_judgement，连带整条sidecar链，改前importtime dual_engine累计约2.75s（load约9，网关导入21.9s累计含满载膨胀）。
落地：包根PEP562懒导出17名、__all__不变；jsonschema移入首次validate()时构建_CONTRACT_VALIDATOR并缓存，校验语义不变（float/bool冒充integer仍拒、未知字段仍拒）。client/protocol/computer仍经判定类继承加载，如实不冒充全断；supervisor仍由启动链其他入口加载，非本刀。
证据：守卫tests/test_backend_coldstart4_guards.py先红1后绿3（判定导入无supervisor/jsonschema、根名懒解析、validate真校验）；加coldstart2/3共7 passed，邻居protocol_jsonschema_equivalence+bool_value 13 passed，均--noconftest标注终态以CI为准；ruff F,E9净；盲抽seed20261229三名真解析。改后importtime：jsonschema零出现，bool_value_judgement链累计0.156s，网关累计5.41s（load约10非低负载如实）；隔离导入墙钟7.6s、jsonschema不在sys.modules（一次后台路由线程竞态曾见True，如实记录）。
未验：CI终态、全量conftest、低负载冷启动真测、真切换、Windows真机、Hughes目检。CI未绿不切换，估计2026-12-31至2027-01-02挂墙不变。不动19052不动Hughes数据。
