# INVENTORY-CHECK 20261227
范围：库存残留面——PCI CDE 组件库存 add/get/list/remove/summary；Shopify/dataguard（tally）、插件/迁移/诊断库存已判定面未重做，探针先实证。
新唯一权威 src/common/inventory_value.py（通用判定委托 compliance_value，IP 用 stdlib ipaddress）。
真缺陷：容器 name/ip/zone/description（含 secret）原样入库存；垃圾 type 串照收致 summary 崩；非 IP 照收；in_cde/in_scope="false" 真值串照收；get/remove 容器 id 崩；list 垃圾过滤崩/照过滤；篡改行崩 summary/list 并虚增计数。
修复：name/type/ip/flag/zone/description 判定，垃圾 ValueError 零写入；精确文本 type 接受、IPv6 接受；垃圾 id 读 None/False；垃圾过滤读空/不过滤不崩；篡改行 list/summary 跳过不计数；remove reason 只留判定文本。
验证：守卫先红 4 后绿 4；回归 PCI 子集 7 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行只跳过不回写（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
