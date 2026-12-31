# ROUTE-CHECK 2026-12-28

路由残留核查（router a-f / routing-b 已判定面不重做）。
24 家对手嘲讽常开到他们嘲我们变态真狠；本批还账点：
非公开/内部/受规管/留本机标记换个拼写就读不敏感、标签容器
声明 fail-open、头分隔影子与大小写双身份、已保存模型
provider/base_url 原样骑行、审计影子键与拆分 secret 进日志。

判定仍归唯一权威 `src/common/router_value.py`；base_url 委托
provider 权威、拆分 secret 委托 org 权威，不另立副本。

## 真缺陷与修复
1. 标记：non_public_data/not_for_publication/unpublished/
   in_house(_only)/hipaa_protected|data/pci_dss/cardholder_data/
   compartmented/special_access_program/controlled_access/
   limited_audience/no_copies/riservato/reservado/取扱注意/
   関係者外秘/비공개/非公開 与 remain_on_device/remain_local/
   device_bound/machine_bound/process_locally/processed_locally/
   handled_locally/locally_only/on_this_machine/
   confined_to_device 此前读不敏感（可改走云端）。现留本机；
   public/non_sensitive/local_news/device_info/privacy_policy/
   sensitivity_training/tlp_clear/hipaa_training/local_history
   仍不敏感。
2. 映射：tags/labels/flags/markers/annotations/badges/
   instructions 容器声明、no_external(_processing)/
   never_external/external_forbidden/remain_local/device_bound/
   process_locally bool 键、may_be_shared/exportable/
   transferable/remote_processing_allowed/offsite_allowed/
   third_party_allowed/vendor_allowed=false 权限否定、
   cloud_allowed=declined/vetoed/revoked/suspended 此前
   fail-open。现留本机；share_count/remote_count=0、
   vendor_id=false、public=true、tags=[public]、
   may_be_shared=true 不误判；data_leaves_device=true
   仍读可离开（批内回归自纠）。
3. 头分隔影子 X_Route/X.Route 与 X-Route 异值并存，现拒绝
   （同值保首形）；能力 Vision/VISION、模型 Qwen/QWEN
   大小写双份现去重保首形；附件精确重复去重。
4. 已保存模型 provider 容器/secret 形、base_url
   javascript:/带凭据此前原样进厂商路由。现判定，垃圾读空；
   deepseek https 与本机 http://127.0.0.1 保留。
5. 审计 Route/route、x-route/x_route 影子双键并存，
   分隔拆分 secret 值原样进日志。现首写胜、拆分 secret
   打码；ttl/epoch -0.0 归一正零。

## 验证
守卫 `tests/test_route_check_20261228.py` 先红 5 后绿 5；
窄回归 router a-f+routing-b+本批 38 passed，
sensitivity b/c+redteam f/i/l/n/p 36 passed/1 红
（data_leaves_device 误判，批内修后复跑 route+p+
sensitivity-c 18 passed）（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述标记/容器声明
今后留本机，影子头/大小写重复今后拒绝/去重，垃圾
provider/base_url 读空。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真模型/真账号。
