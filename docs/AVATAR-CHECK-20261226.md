# AVATAR-CHECK 2026-12-26 头像核查登记

接续 profile-check 登记残留（avatar_url 服务端写面/迁移
str() 化未动）。判定扩入既有唯一权威
`src/common/profile_value.py::avatar_url_or_empty`：avatar_url
只认本 Bot 稳定接口路径 `/v1/workbench/bots/{id}/avatar`
（上传面唯一写入口），其余一律读空。

## 真缺陷与修复
1. 存量/迁移/恢复行 avatar_url 外链、javascript:/data:、
   他人 Bot 路径、非字符串 str() 化原样进前端 <img>
   （跟踪/XSS 面）。现 _bot_row 读面、migrate_snapshot 写面、
   account_backup 恢复写面、avatar-state 快照面同走权威判定。
2. 存量垃圾 avatar_id str() 化原样骑行（_bot_row 两处重复
   赋值）。现读面 _sanitized_avatar_id 只认家族 01-14/
   custom/00，垃圾读空后既有迁移补家族款；快照面同口径。
3. 头像文件名主干碰撞：bot id "a/b" 与 "a-b" 同主干，两 Bot
   共用/覆盖/误删同一头像文件。现非安全 id 带原文哈希后缀，
   安全 id（常态 bot-*）主干不变、存量文件不孤儿。
4. a3m 助手头像：存量 profile 非 dict 崩、子账号存量持有
   保留 xiaotie/贾维斯名原样读回冒充主账号、写面任意
   1-64 字（含换行/路径）落盘。现读面单 token 判定 +
   保留值回默认，写面单 token。

## 已查安全未重做
上传魔数+2MB（validate_avatar_bytes）、先验权再删文件、
avatar_id 家族 TS 判定、shape 词表（profile-check）、
同步 avatar_url 置空、备份头像字节 validate 后落盘。

## 登记残留
- 非安全 id 旧主干头像文件不迁移（新主干带哈希，旧文件
  成孤儿待清理批；常态 bot-* id 不受影响）。
- 存量坏行不回写清洗，读面已清洗。
- integrations 外部 avatar_url 读面未并入（外部系统字段）。

验证：新测先红（权威缺失）后绿；`--noconftest` 主机
高载如实标注，终态以 CI 为准。
