# SOURCE-CHECK-D 2026-12-28

来源残留新形状；source 首批 pipelines/sources、b RSS、
c 影子/隐形/一致性、feed a/b、evidence 已判定面未重做。
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/pipeline_value.py`（主机形状委托
`admin_value.egress_hostname_shape_ok`、拆分 secret 委托
audit 权威），不另立副本。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：密码进 URL、影子主机第二身份、
JSON 重复键后写胜、深嵌记录共享原 dict。

## 真缺陷与修复

1. **URL 凭证/影子主机/编码穿越**：`user:pass@` 凭证、
   下划线主机、`0x7f000001`/`2130706433`/`0177.0.0.1`/
   `127.1` inet_aton 拼写、边缘连字符标签照骑；
   `%2e%2e%2f`/`a%2fb`/双编码穿越、拆分 secret
   路径/fragment 照骑。现拒绝；大小写/尾点/默认端口
   规范为一端点，IDN 转 punycode，localhost/规范
   IPv4/IPv6/café 编码路径保留。凭证改走 headers。
2. **路径编码穿越/header 名注入**：`%2e%2e`/`a%2fb`/
   双编码路径段、拆分 secret 路径照骑；`X Bad`/`X:evil`
   header 名照骑。现拒绝；café 空格文件名、裸 `%` 保留，
   header 名须 RFC token。
3. **深嵌记录共享原 dict**：深度超帽回退返回原 dict，
   调用方篡改/secret 行共享骑行；标量巨 int/inf 照骑。
   现回退读 `{"value": None}`，判定副本拒 inf/NaN 与
   超 10^30 整数、-0.0 归一。
4. **JSON 不严格/巨行裸崩**：重复键后写胜、NaN/Infinity
   照收、巨 int 裸 ValueError、jsonl 同病；txt 巨行无界、
   csv 巨字段裸 `_csv.Error`；篡改 csv_delimiter 裸
   TypeError。现唯一权威 `source_json_loads` 严格判定
   （重复键/常量/超 30 位整数拒绝），jsonl 坏行计错误
   不产记录，txt/jsonl 单行封顶 1,000,000 字符，csv/
   解码错误中性 PipelineError，FileSource 打开重判定
   delimiter/header/json_path。
5. **DB 元组行/连接串/params**：元组行 evil/-0.0/巨 int
   照骑，`file:...?mode=rwc` URI 连接串照收，params
   容器/拆分 secret 值照骑。现元组行走判定副本，连接串
   只认路径或 `:memory:`，params 唯一权威
   `source_params_or_none` 只认有界标量。
6. **API params/篡改 pagination、Memory evil**：params
   容器/拆分 secret 照骑，篡改 pagination 裸 TypeError，
   Memory evil list 子类迭代钩子照跑。现 params 标量
   判定，pagination 唯一 `_judged_pagination` 在 init/
   open/has_more 重判定（篡改读无更多页），API open
   重判定 method/params/json_body/data_key，Memory 只认
   exact list/tuple/dict。

## 验证

守卫 `tests/test_source_check_d_20261228.py` 先红 6 后绿
6 passed；窄回归 source 四批 + pipeline 三批 47 passed，
pipelines + pipelines_deep 225 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：带凭证 URL、影子
主机、编码穿越路径、容器 params、URI 连接串今后拒绝；
JSON 重复键/NaN/巨数今后拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 API/DB 服务器。
