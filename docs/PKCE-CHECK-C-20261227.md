# PKCE-CHECK-C 20261227 授权校验核查续批

唯一形状权威 `src/common/pkce_value.py`（声明 S256 判定
新增于此）+ `src/common/oauth_value.py`（发现文档/保留
参数判定）；S256 计算权威 `src/common/pkce`（Authlib），
verifier 形状 TS 核心仍裁定。pkce 首批/b 与 oauth a–d
已判定面不重做，探针只临时目录先实证全中。

真缺陷与修复：
1. 发现影子声明键藏 plain-only：ZWSP/全角拼写的
   `code_challenge_methods_supported` 使 S256 检查被跳过、
   pkce_s256 读未知；影子 response_types 同理跳过 code
   检查；evil 子类键在查找跑 eq 钩子崩。现
   `discovery_doc_or_none` exact dict/键、已知字段影子
   拼写整份拒绝。
2. 影子 S256 值造真：全角 `Ｓ２５６` 经通用标签规范化
   读 S256，plain-only 厂商被报支持 S256。现
   `declared_s256_or_none` exact token 判定，影子/小写/
   容器声明拒绝。
3. 分隔保留名：`code-challenge`/`code challenge`/
   `code.challenge` 等分隔拼写照进 extra_authorize_params；
   authorization_url 查询串预置
   `code_challenge=evil&code_challenge_method=plain`（含
   百分号编码/大小写影子）与后拼真实参数重复，取首值
   的服务器读 evil 对。现 squashed 保留判定同判 extra
   与预置查询，合法 prompt 查询保留。
4. pending verifier 字符集松于兑换：`+`×43 等篡改
   pending 照过 pending 判定、兑换才拒。现委托
   `verifier_or_none` 唯一权威。
5. 尾换行不一致：TS 核心旧 `$` 怪癖接受 43–128
   unreserved + 尾 `\n` 并铸 challenge，兑换面
   `verifier_or_none` 却拒同一 verifier。现 TS 核心
   去怪癖，铸造与兑换同判定；TS/双引擎旧断言同步
   fail-closed（只加强）。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、真厂商账号、Windows 真机。
