# HEADER-CHECK 2026-12-27

请求头残留面核查（header-sweep/bearer/host/origin/cors 已判定面不重做）。
判定仍归唯一权威 `src/common/http_headers.py`，出站外壳 `http_value` 只读判定快照。

## 真缺陷与修复（探针只临时目录先实证）
1. evil str 子类 strip/lower/split 钩子造转发 IP、Content-Type multipart、
   冲突头名；evil dict items() 造 Authorization。现全 exact 类型，
   exact dict 只读真实内容，自定义映射/生成器拒绝，已知框架映射有界读。
2. 无界头数/名长/值长/总量照收（10 万头、1MB 值）。现封顶
   1000 头 / 名 256 / 值 65536 / 总量 4MiB，长度先判。
3. bidi/格式符值照存、secret 形头名进异常文案。现 Cf/Cs/Zl/Zp 拒绝，
   错误文案不带原名原值；OWS 判定面统一剥离。
4. 篡改 HttpHeaders._data 崩面；scope 冲突 evil 名造假冲突、超限漏查。
   现读面走判定快照，冲突判定 exact 容器/类型、超限 fail-closed。
5. http_value 二次读原输入：evil items 造头、生成器耗尽静默空。
   现单次判定读 judged.items()，重复冲突错误不带头名。

## 验证
守卫 tests/test_header_check_20261227.py 先红 5 后绿 5；窄回归
守卫+header-sweep+multidict 等价+bearer+host-e 63 passed
（--noconftest 高载标注，稀疏树抽临时目录+error_types 补齐，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真浏览器/真上游。
