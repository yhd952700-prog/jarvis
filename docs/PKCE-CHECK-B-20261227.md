# PKCE-CHECK-B 20261227 授权校验核查续批

唯一形状权威 `src/common/pkce_value.py`；S256 计算权威
`src/common/pkce`（Authlib），verifier 形状 TS 核心仍裁定，
本批只收紧探针事实提取与消费面。pkce-check 首批与
oauth a/b/c 已判定面不重做，探针只临时目录先实证。

真缺陷与修复：
1. evil 子类 encode() 谎报：Authlib 哈希的字节与兑换时
   呈现的 verifier 不是同一串，challenge 对不上。现
   code_challenge_s256 只认 exact str，子类按 other 判定
   拒绝；pkce_value 三判定同样 exact + 长度先判（巨串
   O(1) 拒绝，不拷贝不正则）。
2. 巨 verifier 无界计数：2M 字符逐字计数 0.8s。现超长
   只报真长度 + 全 other 计数（和=长度），不迭代不拷贝，
   TS 核心仍裁定。
3. verdict 垃圾崩面：非 dict 裁定 AttributeError、evil-eq
   action。现 exact dict + exact str action，否则
   ValueError fail-closed。
4. ConnectApps begin_oauth 未判定（连接中心面已判、此面
   没判）：裸串 scopes 逐字拆 "r e p o"、secret scope/
   redirect/client_id、容器 redirect/client_id、javascript:
   redirect 照进授权 URL。现 redirect 走
   authorize_redirect_or_none（委托 oauth_value endpoint
   判定 + http/https），scopes 走 string_list，client_id
   走 client_id_or_none，actor 判定。
5. 连接中心 redirect 子类 startswith() 谎报 javascript:
   照进 URL；client_id secret 形照骑。现同上判定。
6. 回调面：ConnectApps code/state 容器/evil encode、
   pending 行 redirect 篡改、scopes 坏 JSON 崩回调；连接
   中心 pending 篡改缺键 KeyError 崩。现 exact 判定、
   stored_string_list 读面清洗、缺键 fail-closed。

验证：守卫 tests/test_pkce_check_b_20261227.py 先红后绿
6 passed；窄回归 pkce 首批+authlib 等价+oauth 三批
52 passed，connect_apps_backend+connect_check_b+dual
pkce 16 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、真厂商账号、Windows 真机。
