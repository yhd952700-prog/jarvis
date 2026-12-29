# HEADER-CHECK-C 2026-12-28

请求头残留新形状核查（header 首批已判定面不重做，header-b
停线未改码本批接管）。判定仍归唯一权威
`src/common/http_headers.py`（空白字形集委托 principal）。

## 真缺陷与修复（探针只临时目录先实证）
1. 折叠拼写 Host 读真回环：全角/上标/圈号/罗马数字拼的
   localhost/127.0.0.1 被 IDNA 折成真主机，Unicode 句点
   `localhost。` 读 `localhost.`，NBSP/表意空格包裹 strip
   读真主机。现与 Origin 同口径拒绝折叠/句点，只剥 OWS；
   真 IDN（münchen/café）保留。
2. 超长转发/中继身份头在场漏读：值 >512 字符读不在场，
   中继手机可借超长头冒充本机、转发来源读本机。现任意
   长度非空在场，转发值截断回填由调用方 IP 判定
   fail-closed。
3. 冲突名单容器形静默空：names 为 set/生成器时
   scope_header_conflicts 返 ()，冲突第二头漏查。现有界
   消费任意迭代名单；值比较 OWS 统一剥离。
4. C1 控制/空白字形/非字符头值照骑：\x80-\x9f（ASGI
   latin-1 obs-text 形）、Hangul filler/Braille blank、
   U+FDD0/U+FFFE 照存。现拒绝，obs-text é/中文/HTAB 保留。
5. `$` 正则锚放行尾随换行：头名 `x-a\n`、Content-Length
   `5\n`、Content-Type `text/html\n` 照收；Content-Type
   NBSP 包裹 strip 造值。现锚 `\Z`、只剥 OWS。

## 验证
守卫 tests/test_header_check_c_20261228.py 先红 5 后绿 5；
窄回归 header c/首批+sweep+host-e+cors-f+csrf-b+origin-e+
referer 67 passed（--noconftest 高载标注，稀疏树补
error_types/scripts 后全绿，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。
部署注意：折叠/句点 Host、含 C1/空白字形/非字符头值、
换行形头名/整数/Content-Type 今后拒绝；超长身份头今后
读在场。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真浏览器/真上游。
