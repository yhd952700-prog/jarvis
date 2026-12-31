# RELAY-CHECK-C 2026-12-27

中继残留面续批 c；首批+b 已判定面未重做。判定扩唯一权威
`src/common/relay_value.py`，lan_relay 本体消费。探针先实证
（只临时目录）。

## 真缺陷与修复
1. **未知内部头透传**：手机自带 `x-jarvis-role/principal/
   owner/anything-new` 此前原样进带共享密钥的网关请求。现
   x-jarvis-* 全族剥离，中继自己写真值；唯一例外前端选空间
   的 `x-jarvis-space-id`（既有契约，网关仍核成员资格）。
2. **Cookie 重复歧义**：空值重复 + 有效值放行；8192 截断
   后藏重复 Cookie 放行。现重复（含空）/超长一律
   fail-closed，不截断判定。
3. **secret/bidi/代理字符骑行**：会话 display/scope/
   permissions/principal（含 api_key 键）与设备 name/ip 的
   secret 形、bidi、代理字符原样进状态/日志/bootstrap，
   代理字符更让 json 编码崩面。现展示字段判定、敏感键丢弃、
   ip 只认真 IP。
4. **限流表无界二次方**：Pair/Login 失败表无界且每调用
   全表重建，3000 来源 IP 约 15 秒、20000 挂死限流面
   本身；未来锁定 retry 可达 1e9。现封顶 1000 键、过期
   剪枝、未来锁定钳到冷却上限、全局计数仍 fail-closed。
5. **线程槽类级共享**：局域网面 64 条慢连接占满管理面，
   关开关/踢设备进不来。现按服务器实例独立槽。
6. **HEAD 脱节与敏感缓存**：管理面 HEAD 带 body；自生成
   JSON/HTML/配对跳转（会话令牌、配对码页）无
   Cache-Control。现 HEAD 无 body、全部 no-store。
7. **配对歧义与跨站**：重复 code 先胜；POST 配对无 Origin
   判定跨站可消费配对码；会话入口任意方法回令牌。现重复
   code 按失败计、POST 过 origin 判定、会话只 GET/HEAD。
8. **篡改回写与弱令牌**：设备表篡改 extra 字段 _save 原样
   回写、add 无界；admin/relay 令牌文件短弱值照收。现落盘
   逐行清洗、设备封顶淘汰最久未见、弱令牌轮换。
9. 其余：管理撤销 id 形状与设备表不一致放宽对齐；上游头
   扫描封顶；首页注入 content-type 主类型精确判定；
   bootstrap 转义 U+2028/2029。

残留：请求体整段读入封顶 256MB 真流式另批（首批登记）；
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、真手机中继、Windows 真机。
