# PACKAGING-CHECK 2026-12-27 打包核查

范围：`packaging/build_info.py` 构建清单/发布门残留面（notice-check-b
声明生成器、license-check-b、supply/sbom、formal-package 已判定面不
重做）。探针只临时目录先实证全中。判定唯一权威新增
`src/common/packaging_value.py`（严格 JSON 委托 `atomic_value`、
secret 形委托 `redaction`；纯标准库，打包门在 release venv 之前跑）。

## 真缺陷（已修）
- 清单篡改照验：digest/file_count/total_bytes/单文件 bytes 改掉、
  重复条目遮盖首行，verify 照过。现 schema/非空/唯一条目/计数/
  总字节/摘要全对账，bytes 与 sha256 双核。
- 空清单验空 payload、裸串/容器 files 裸崩、重复 JSON 键翻转。
  现严格 JSON 有界读（重复键/NaN 拒）、垃圾中性 BuildInfoError。
- secret 形 build info（api_key 等）骑行进随包清单。现 plain-JSON
  判定封顶、secret 键/值拒绝。
- payload 内符号链接按目标内容哈希（界外文件混入）、符号链接输出
  跟随覆盖目标。现链接/特殊文件拒绝打包，落盘原子替换链接本身。
- 发布门：artifact `../` 穿越出发布目录、空/重复 artifacts、bytes
  不对账、容器 acceptance/test_status 读 accepted、重复键
  pending→accepted。现相对路径判定、非空唯一、bytes/sha 双核、
  exact 文本、严格 JSON。
- release_manifest 输入照信：穿越/重复/空 artifact 名、容器 build
  裸崩、commit 垃圾、acceptance 任意串。现全判定 fail-closed。
- ui2 manifest icons 裸串崩、图标 src 穿越读界外文件；APP_VERSION
  重复定义首行胜。现 icons exact 形状+相对路径判定，版本唯一+形状。
- allow_dirty/require_accepted 真值垃圾、expect_head 任意前缀。
  现真 bool、7–40 位 hex。

## 验证
守卫先红 5 后绿 5；窄回归守卫+installer parity+dual sbom
362 passed / 5 红为稀疏树缺文件基线同红（stash 对照，`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）；payload 若真含合法符号链接此后拒绝打包，须改
实文件或另行登记。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机 payload/安装、真账号。
