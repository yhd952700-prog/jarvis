# NETWORK-CHECK 20261227
范围：网络总线残留面（kernels/network bus/adapters/history）；lan/relay/gateway/router 已判定面未重做。
真缺陷：篡改 _routes/_adapters/_message_history 崩 route/stats；history 裸串原样回、limit 0/-1/bool/串语义错或崩；_history_errors 裸串逐字拆；handler 垃圾注册崩；serialize/deserialize 无界无判定；HTTP 异常原文含路径回吐、WS metadata 篡改崩；adapter.send 异常崩 route、假成功 "false" 读成功；history_path 容器照收、_max_history 篡改崩；Message.to_dict 篡改崩。
修复：唯一权威 src/common/network_value.py，总线 _normalize 规范化，fail-closed，中性报错。
验证：守卫先红8后绿8；回归 network+router-d+network_gateway 46 passed（--noconftest 高载标注）。
紧急附带：常驻网关树被删已重建 integration 1254ec5a0，ensure 加 PYTHONPATH，health 200，ready 503 degraded 1项。
未验：CI终态、全量conftest、Windows真机、真外部传输。
