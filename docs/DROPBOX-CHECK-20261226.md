# DROPBOX-CHECK 2026-12-26

Dropbox 适配器本体核查。判定唯一权威
`src/common/dropbox_value.py`（通用布尔/计数/深拷贝委托
`crm_value`，配置形状归 `integration_value` 既有权威未
重做）。守卫 `tests/test_dropbox_check_20261226.py`，
离线 mock，探针先实证、先红后修。

## 真缺陷与修复

1. **kwargs 审批单漏入/未知键照发**：`approval_id` 经
   **kwargs 原样进 list/search/paper/share 载荷，
   未知键照发。现白名单逐键判定，approval_id 不进
   载荷，未知键零调用拒绝。
2. **假值旗标/枚举冒充**：`recursive="false"`、
   `include_deleted="false"`、`direct_only="false"`、
   `force_async="false"`、`autorename="false"` 照发；
   `mode="add"`/`file_status="active"` AttributeError
   崩；读面 is_downloadable/has_more/email_verified/
   is_deleted="false" 原样骑行读真。现写面须真
   bool/枚举本体，读面只有真 True。
3. **形状垃圾照发/崩面**：list path/query/doc_id/rev
   照发，相对路径照发，limit="x"/True/-1、mode=
   "banana"、sort_by list、settings list/垃圾
   visibility、javascript: 共享链接撤销、字符串
   file_data、content 非字符串照发。现写面全判定
   零调用拒绝，路径只认根/绝对路径/id:/rev: 引用，
   settings 白名单，URL 只认 http(s) 无 userinfo。
4. **读面崩整表/repr 骑行**：entries/matches/links/
   revisions/users 坏行崩整表，id/name/size/email/
   account_id 容器原样骑行，javascript: 共享链接/
   头像、负 size、cursor 123、doc_ids 垃圾原样，
   extra 浅别名。现坏行跳过、字段清洗、extra 深
   拷贝，数据类直构同判定。
5. **connect 身份崩/骑行**：name 为字符串时
   AttributeError 崩，account_id list 照样 CONNECTED
   骑行。现无合法 account_id 读 ERROR 拒绝，email/
   name/team 清洗。
6. **裸串逐字/照发**：`get_users_batch("dbid:abc")`
   裸串照发服务端、应答 dict 逐键迭代崩。现裸串是
   一个条目，应答非 list 读空、无 account_id 行跳过。

## 残留

- 存量坏行不回写（删数据待 Hughes 批）。
- upload mode=update 仍发字符串值（Dropbox union
  形需 rev 参数，另批）；分片上传未实现形状不变。
- CI 终态、全量 conftest、常驻旧树、Dropbox 真
  账号未验，终局证明仍是 CI。
