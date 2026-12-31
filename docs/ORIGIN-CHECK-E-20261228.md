# ORIGIN-CHECK-E 2026-12-28

来源核查续批 e（接管停线 origin-d）：origin 残留新形状。
origin 首批/b/c、cors a–e、csrf a/b、websocket、referer
已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/origin_value.py`（折叠 authority
判定一处，Origin/Host/Referer/urls 四面共用；端口 ASCII
判定归 `url_parse` 唯一权威），不另立副本。24 家嘲讽按
Hughes 令常开到变态真狠，本批还账点：折叠拼写读真
回环、非 ASCII 数字端口崩面、编码 secret 骑 Referer。

## 真缺陷与修复

1. **UTS46 兼容折叠第二身份读真回环**：全角/上标/圈号
   数字、罗马数字 ⅼ、表意句点（。/．/｡）拼的
   127.0.0.1/localhost/example 被 IDNA 折成真回环/真
   主机，照进 canonical Origin、Host 同源、Referer
   同源与 urls 同源判定；浏览器序列化形永不这样写。
   现 authority 主机任一非 ASCII 字符 NFKC 折成纯
   ASCII 字母/数字/连字符、或用 Unicode 句点分隔，
   即拒绝。真 IDN（münchen/café/中文 → xn--）保留。
2. **非 ASCII 数字端口崩面/折叠**：圈号/上标数字
   `isdigit()` 为真而 `int()` 抛 ValueError 未捕获，
   Origin 解析直接崩（500）而非 fail-closed；全角/
   阿拉伯数字端口 `int()` 折成真端口照放行。现
   url_parse 端口只认 ASCII 数字（方括号/裸主机两路）。
3. **Referer 编码/拆分 secret 照骑**：百分编码、双重
   百分编码、命名实体（`s&lowbar;k-…`）、Unicode
   连字符拼的 secret 路径/查询两判定都不命中；明文
   拆分 secret（`s_k-…`）整 URL compact 把主机数字
   粘到路径前也躲过。现解码（有界三轮）+ 实体 +
   连字符折叠后同判，并按段判拆分 secret。café
   百分编码/明文路径保留。

## 验证

守卫 `tests/test_origin_check_e_20261228.py` 先红 3 后
绿 3；窄回归 origin 首批/b/c/e + cors a–e + csrf a/b
+ referer + websocket + url-sweep **61 passed / 2 红**
（`--noconftest` 高载标注，终态以 CI 为准；2 红为
稀疏树缺 scripts/sidecar，补齐稀疏后复跑 2 passed）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

## 残留与部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：折叠拼写主机/Unicode
句点 Origin/Host/Referer 今后拒绝（真 IDN 与规范形
不变），非 ASCII 数字端口今后拒绝不崩，编码/拆分
secret Referer 今后不读同源。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真浏览器/
真账号。
