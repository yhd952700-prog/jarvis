# OAUTH-CHECK-B 20261227 授权核查续批

范围：oauth 残留面——preset/custom 歧义、网关 pending 篡改、
transport/store/bundle 形状、刷新后仍过期。oauth-check /
pkce-check / integration-check-b 已判定面未重做，探针先实证。
判定扩唯一权威 `src/common/oauth_value.py`
（bundle_raw_or_none / pending_created_or_none / 过期上限），
space 判定委托 session_value.scope_id_or_none。

真缺陷与修复：
1. preset+custom 双给静默 custom 胜：落库篡改 preset=chatgpt
   + custom 邪恶端点，refresh_token 照发 custom token_url 却
   顶 preset 名。现双给拒绝；custom+异 client_id/redirect
   同拒，同值回声照常（网关 custom 流）。
2. custom dict extra 保留键照收、垃圾静默丢弃（配置被悄改）。
   现 extra_params_judged 判定拒绝。
3. refresh 篡改 bundle raw（int/dict/object）json.loads 裸崩
   TypeError；parse_token_bundle 无界整读。现 bounded
   str/bytes 判定，垃圾读无 refresh、无束。
4. transport 通用异常原文回吐（可带 URL/Key）；discovery 同。
   现 network_error 中性。client_secret 容器照进表单、store
   get/set 异常原文回吐、保存失败冒充成功面。现 secret 判定
   零 transport 拒绝，store 失败中性 storage_failed。
5. ensure_fresh 刷新后束已过期照返死 token；expires_at 天文
   值永不过期。现刷新后过期 token_expired、天文值读过期。
6. _scoped_get 归属容器 str() repr 骑进 store 查询、显式垃圾
   space 照传。现判定，垃圾归属读 legacy ""、垃圾显式读 None
   零查询。
7. 网关 pending 篡改记录（str/None/inf/未来 created_at）崩
   _prune_pending 拖垮全部 oauth start、未来戳延长 TTL、
   callback 裸崩。现篡改记录丢弃、callback invalid_state。
8. HttpResponse text 无界保留。现封顶 2000。

验证：守卫 `tests/test_oauth_check_b_20261227.py` 先红 9 后绿
9 passed；回归本批+oauth 首批守卫 21 passed / pkce 4 红为
稀疏树缺 sidecar/ 既有环境（--noconftest 高载标注，终态以
CI 为准）；discovery 收集红为稀疏树缺 model_hub 路径既有
环境；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、真厂商账号、Windows 真机。
