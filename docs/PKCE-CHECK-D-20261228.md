# PKCE-CHECK-D 20261228 授权校验核查续批

唯一形状权威 `src/common/pkce_value.py` + `src/common/oauth_value.py`
（保留参数判定）；S256 计算权威 `src/common/pkce`（Authlib），
verifier 形状/强度 TS 核心仍裁定铸造面。pkce 首批/b/c 与
oauth a–e 已判定面不重做，探针只临时目录先实证全中。

真缺陷与修复：
1. 弱 verifier 照铸照兑：`a`*43、`ab`*22、重复密码等可预测
   verifier 能铸 challenge、过 pending 与兑换判定——看见
   challenge 的人猜得出 verifier，PKCE 形同虚设。现铸造
   （TS 核心 distinct/period 事实，verifier 不进 IPC）、
   pending、兑换三面同判：distinct ≥16 且无 ≤16 周期；
   生成的 86 字符随机 verifier 与 RFC 向量远在门上。
   旧测试弱夹具配套换强向量（只加强）。
2. 保留查询上限绕过：`authorize_url_has_reserved_query`
   只查前 128 对，128 对填充后预置
   `code_challenge=evil&code_challenge_method=plain` 照过，
   取首值的服务器读 evil 对。现全查（URL 长度封顶扫描）。
3. redirect 明文/私网/fragment：connect 面
   `authorize_redirect_or_none` 接受公网/私网 http 与
   fragment redirect_uri，model-hub 面却拒绝。现同口径：
   https，或 http 仅 loopback（委托 loopback 权威，
   解析委托 url_parse 权威）；userinfo/fragment 拒绝。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：弱
verifier 的存量 pending 今后拒绝兑换，重新发起即可。
未验：CI 终态、全量 conftest（高载 OOM 一次，窄回归
标注）、常驻旧树、真厂商账号、Windows 真机。
