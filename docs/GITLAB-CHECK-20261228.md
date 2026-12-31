# GITLAB-CHECK 20261228 — GitLab 残留判定

基线 integration `91ebc1276`（adapter-check-d 刚落 GitLab 本体，
本批只查残留新形状未重做）。探针只在临时目录先实证，判定仍
归唯一权威 `src/common/gitlab_value.py`（文件路径委托
archive_value、影子折叠委托 principal_names、键判定委托
catalog_value，不另立副本）。24 家嘲讽按 Hughes 令常开到
变态真狠。

## 探针实证真缺陷（基线全中）

1. **身份第二拼写**：项目路径 device 段（con/con.txt/com1）、
   双点、尾连字符、`.git` 后缀照作身份；分支空/点/点始/
   `.lock` 组件、编码穿越、全角斜杠、HEAD 照判；文件路径
   编码穿越/ADS/设备名/尾点/实体段照编码发送。
2. **影子重复/影子数字**：全角 labels/assignees 与裸名双份
   发送；全角/阿拉伯数字、前导零、填充 id 照读真 id，
   connect 接受全角数字假身份。
3. **extra 骑行**：影子/同义词凭据键（全角 token、
   client_secret、refresh/csrf token、cookie、jwt、x-api-key、
   auth、credentials、tokens、password2）照骑，影子重复键
   双份，-0.0 照骑，影子 URL 键（webUrl）不清洗。
4. **URL/SSH 读面**：查询凭据参数（private_token=…）、
   百分编码 host 照骑读 URL；ssh 端口 99999、边缘/空 host
   标签、穿越路径段照骑克隆 URL。
5. **传输崩**：深嵌套 JSON RecursionError 裸崩、影子重复
   JSON 键双份；RateLimit 巨数字头 int() 上限崩、全角
   数字照读真限额；篡改令牌 ZWSP/DEL/bidi 照发。
6. **清不掉/读不真**：update 清 labels/assignees 空列表
   被拒永远清不掉；影子 state（全角 merged）读不 merged，
   垃圾 default_branch/sha 照骑解析面；变量 Cf 值照发。

## 修复

- 路径段拒 device/双点/尾连字符/.git；分支按 git 组件
  规则判定；文件路径委托 archive 权威且须规范形 exact。
- labels/assignees 影子折叠去重；id 只认 exact ASCII
  规范数字；变量值拒 Cf/Co/Cn。
- extra 凭据键按 squashed 判定（含 token/secret 后缀），
  影子重复键丢后行，影子 URL 键同清洗，-0.0 归一。
- 读 URL 拒凭据查询参数与编码 host；ssh 端口/host 标签/
  路径段判定。
- strict JSON 深嵌套/影子重复键判 ValueError；RateLimit
  头 exact ASCII 有界判定；令牌发送前复判不可见字符。
- update 空 labels/assignees 真清除；state 影子读真词、
  垃圾读空；default_branch/sha 判定读面。

## 验证

- 守卫 `tests/test_gitlab_check_20261228.py` 先红 4 后绿 4。
- 窄回归 gitlab + adapter-d/c + trello + clickup-b
  **29 passed**（`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；tests 零删除。

## 残留/部署注意

- 存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 部署注意：device/边缘项目路径、畸形分支组件、编码
  穿越文件路径、影子数字 id 今后拒绝/读空；凭据查询
  参数 URL 读空；空 labels/assignees 现在真清除。
- 未验：CI 终态、全量 conftest、常驻旧树、真 GitLab
  账号/自托管实例、Windows 真机。
