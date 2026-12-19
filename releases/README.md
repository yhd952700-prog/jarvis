# releases/ — 正式发布记录结构

每版一个目录 `releases/<MAJOR.MINOR.PATCH>/`，内含发布八件套（见
`src/upgrade/release_record.py: RELEASE_EIGHT_PIECES`），核心是
`RECORD.json`（版本/Commit/变更/依赖/Schema/API/兼容/构建时间/SHA256/测试）。
发布前 12 项验收（`PRE_RELEASE_ACCEPTANCE_12`）全过才可落正式记录；
测试不过不发布。版本对应 Commit + Tag + 构建记录；禁安装目录改码、
禁临时补丁叠正式版。

当前 2.0.0：先修复验收再建基线，**不作可信基线**
（`baseline_trusted=false`），故此处不落 2.0.0 正式记录，只留模板。
`TEMPLATE-RECORD.json` 为每版记录模板，`CHECKLISTS.md` 为 12 验收 +
八件套清单。落正式记录前用唯一入口校验：`python -m src.upgrade
release-record --record releases/<X.Y.Z>/RECORD.json --previous-version
<上一版>`；兼容 snapshot 用 `python -m src.upgrade compat-matrix --out
releases/<X.Y.Z>/compat-snapshot.md` 生成。
