# RELAY-CHECK 2026-12-26

判定收归新唯一权威 `src/common/relay_value.py`（身份头名单
委托 `http_headers` 既有 `RELAY_IDENTITY_HEADERS` /
`FORWARDED_IDENTITY_HEADERS`，不另起第二名单）；中继本体
`scripts/ops/lan_relay.py` 消费判定。xff-check 网关侧已覆盖
面（uvicorn proxy_headers、本机门拒中继头、限流桶）未重做，
其登记残留「lan_relay 本体仍透传手机转发头」本批清掉。
探针先实证。

## 真缺陷与修复
1. **非 ASCII 秘密崩面且失败不计数**：配对码/设备 secret/
   管理令牌带非 ASCII 使 `compare_digest(str, str)` 抛
   TypeError，配对失败计数在崩面后永不增加，可无限猜 6 位
   码。现 `secret_equal` 字节比较，垃圾一律 False 走正常
   失败计数；重复 Authorization 头冲突拒绝。
2. **手机身份/鉴权头双发与透传**：大小写变体
   `x-jarvis-relay`/`authorization`/`x-jarvis-token` 与中继
   写入头并存双发；X-Forwarded-*/Forwarded/X-Real-IP 等
   转发身份头、Connection 点名的 hop 头、内部证明/签名/
   view-as 头透传；健康面（无 session 形）透传手机鉴权头，
   空令牌会话放行手机自带令牌。现上游头大小写去重首条
   胜、全剥后只写真值（Host/令牌/渠道/设备/真实 IP/共享
   密钥），健康面同口径带设备身份。响应面剥 hop/Connection
   点名/`x-jarvis-relay`/`x-jarvis-token` 与同名中继 Cookie，
   同名响应头只发第一条（Set-Cookie 除外）。
3. **编码路径绕封锁**：`/v1/%61uth/login`、`/%64ocs`、
   双斜杠、点段、反斜杠、`%2f` 形绕过局域网封锁与开发
   接口封锁；`/docsXYZ` 子串误伤。现规范路径（解码/归一）
   段边界判定，垃圾路径 fail-closed；转发目标只留
   path+query，绝对形/fragment 不原样送网关，地址超长拒绝。
4. **请求体无上限与 keep-alive 脱节**：`_read_body` 无上限
   读入内存、垃圾/负 Content-Length 照收或留 body 在
   socket；早退响应不消费 body，残留字节被当下一请求解析；
   分块请求体被忽略同样脱节。现长度纯数字判定封顶
   256MB（对齐网关最大档）、重复冲突拒绝、分块拒绝、
   未消费 body 的响应一律 `Connection: close`；表单码
   超限关连接；上游响应长度冲突/超限拒绝，流式写失败关
   连接；首页/健康/换令牌/网关互通读入封顶；连接线程
   封顶 64、socket 超时。
5. **会话过期不换与假 root**：缓存会话不查过期，死令牌
   永久注入手机 401 循环；`is_root="false"` 读真、
   permissions 裸串骑行进 bootstrap。现会话清洗（令牌
   形状、过期、is_root 只认真 True、权限名单）为唯一
   口径，过期/垃圾缓存重新换令牌，换不到诚实失败不回
   旧令牌。
6. **设备表垃圾行崩面与损坏覆盖**：secret 数字/名字容器/
   last_seen 字符串使 identify/list/touch 崩面，tokens 裸串
   逐字拆，损坏 devices.json 读空后保存静默覆盖。现行
   清洗（垃圾行不冒充设备、不当外键回写）、损坏文件先
   隔离保留 `.corrupt-<ts>` 再空表、外键原样保留；写文件
   唯一 tmp 名防并发互覆、权限先收紧；管理/共享密钥文件
   垃圾形重新生成。
7. **其余形状**：后端地址只认回环（共享密钥不外发）、
   端口真整数判定、手动轮换配对码重置全局失败计数（此前
   新码仍被判耗尽）、撤销名单裸串不逐字拆且封顶、设备
   id 进网关路径转义、撤销令牌垃圾跳过且连接必关、Origin
   重复/带 userinfo/路径查询拒绝、配对页 code/hint 转义、
   访问日志字段有界加锁、局域网地址只报私网/CGNAT、
   失败计数表封顶修剪。

## 登记残留
- 请求体仍整段读入内存（封顶 256MB）；真流式转发另批。
- 存量坏行读面清洗不回写（删数据待 Hughes 批）；损坏表
  隔离文件保留待人工处理。
- 配对码仍在 pair URL 中（管理面本机可见，手机扫码形）。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真手机中继/Windows 真机。
