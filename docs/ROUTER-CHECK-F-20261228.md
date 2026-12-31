# ROUTER-CHECK-F 2026-12-28

范围：路由残留本地保留复合标记/复数与制度标记/权限否定同义词/
治理位置键/headers 大小写双身份。router a–e、redteam 首批–p
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/router_value.py`，不另立副本。

## 真缺陷与修复
1. 本地保留复合标记作值照走云端：stay_local/must_stay_local/
   on_device_only/local_processing_only/offline_processing/
   never_leave_device/do_not_forward/no_external_sharing/
   cloud_forbidden/limited_distribution/for your eyes only/
   need-to-know basis 读不敏感（bool 键面早已判定、值面漏）。
   现复合标记同判留本机；public/unclassified/non_sensitive/
   tlp_clear/shareable/local_news/device_info 仍不敏感。
2. 复数/制度标记漏判：secrets/credentials/passwords/mnpi/
   material_nonpublic/embargo/itar_controlled/公司内部/内部
   读不敏感；contains_secrets/has_credentials/PIIContaining
   bool 键漏判（缩略驼峰不拆词）。现敏感 token 补复数/制度词，
   驼峰拆词加缩略边界，inf 等级留本机。
3. 权限否定同义词漏判：cloud_allowed=0.0、can_share/may_share
   =false、sharing_allowed=not_permitted、export_allowed=
   refused 读不敏感。现浮点零/否定同义词/share 限定键同判；
   share_count=0 计数键不误判，can_share=true 仍不敏感。
4. 治理/位置键漏判：governance=confidential、policy=
   local_only、processing_location=on_premises、
   storage_location=local、retention_policy=local_only 读
   不敏感。现 governance/policy/location/jurisdiction/
   retention 键 token 同判；governance=public、region=eu-west
   仍不敏感。
5. headers 大小写双身份：X-Route=local 与 x-route=cloud 并存
   （HTTP 头名大小写不敏感）。现大小写重复异值拒绝、同值去重。

## 验证
守卫 tests/test_router_check_f_20261228.py 先红 5 后绿 5；
窄回归 router a–f + sensitivity-b 33 passed、redteam
首批/b/c/f/i/l/n/p 39 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：上述本地保留/复数/制度
声明今后留本机，headers 大小写异值重复今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真模型/账号。
