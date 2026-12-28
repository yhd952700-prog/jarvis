# GMAIL-CHECK 20261227

范围：Gmail/Calendar/Sheets 读面与 google_value 判定残留；mail-check-c（规则/发送/apply）、email-check（同步/政策/typo）、Brevo/附件已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/google_value.py`（secret 形委托 redaction.contains_secret，token 委托 gdrive_value）。

真缺陷与修复：
1. evil 子类钩子：str strip 把查询/id/文字读成 secret、list 迭代造关键词、dict get/items 崩回吐、int 子类 max_results。现全 exact 类型，钩子永不跑；allow_empty/空串比较不再触发 evil eq。
2. secret/bidi 骑行：消息行 api_key/threadId、id/snippet/主题、事件标题/htmlLink/meet uri 的 secret 形与 bidi 控制符原样回。现 _clean/gw_text_value 拒 Cc/Cs/Cf 与 secret 形；消息行只留 id/threadId；meet 只认 https://meet.google.com/，html_link 只认 https。
3. 重复 From 头后者胜换发件人。现重复头读空（歧义丢弃），头扫描封顶 100。
4. 无界：消息行 5000、关键词、sheet 读/写行列格、calendar items 无界。现行 50、关键词 100、sheet 读 10000 行/256 列/10 万格、写 1000 行/256 列/10 万格、items 50。
5. 篡改客户端属性：_token 垃圾照进 Authorization、_calendar_id 子类照拼 URL、property 钩子。现实例字典读 + 使用时判定，未接通诚实抛错；transport 同读实例字典；Meet 抠取 exact str 有界 https。

验证：守卫先红 4 后绿 5；窄回归守卫+mail-check-c+email-check+google-check 24 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除（空消息行 {} 为 google-check 既有契约保留，下游按 id 过滤）。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Gmail/真账号。
