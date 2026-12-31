# Jarvis · 贾维斯 视觉规范

> 状态：内部规范 + 官网骨架本地预览。**未发布**；官网销售页与宣传物料的最终
> 文案/投放等商业化定稿（W9），本文件不定价、不承诺上线时间。
> 品牌锁文：`Jarvis · 贾维斯`（README 头、工作台侧栏），绝不改；
> 字面单一来源 `src/brand.json`（见 docs/BRAND-CANON.md）。

## 1. Design Tokens 唯一权威（2026-12-19 收敛）

| 角色 | 文件 |
|---|---|
| 唯一权威 | `ui2-clean/index.html` 的 `:root` 块（84 个变量，暖纸面） |
| 生成镜像（禁手改） | `design/tokens.json`（机器可读，逐字镜像 :root） |
| 生成器 | `scripts/generate_design_tokens.py`（`--check` 核对漂移） |
| 运行时副本 | `ui2-workbench/index.html`（`ui2-clean/sync-workbench.py` 同步，md5 相等） |

改颜色/字体/间距/圆角只改 ui2 `:root`，再跑生成器同步镜像；
变量全表与截图基线见 `docs/visual-baseline-20261219.md` §4。
单浅色主题，无深色变量组，无网络字体；全局字体栈
`-apple-system,"PingFang SC","Microsoft YaHei",sans-serif`。

## 2. 旧 console 世代 tokens（冻结，非权威）

`console-src/src/styles/tokens.css` 与 `design/site/index.html` 内的
`--jarvis-*` 旧值（白底/浅灰卡/橙）已冻结：不再生成同步、不再是
设计权威，值保持不变以保旧控制台回滚面外观零变化，随旧控制台
退役登记（`docs/console-retirement-20261219.md`）串行删除。
冻结值登记（对比度门禁 `scripts/a11y_contrast.py` 仍读 tokens.css）：

| token | 值 |
|---|---|
| `--jarvis-bg` | `#FFFFFF` |
| `--jarvis-card` | `#F5F5F5` |
| `--jarvis-rail` | `#F5F5F5` |
| `--jarvis-accent` | `#E8821E` |
| `--jarvis-accent-ink` | `#A8540D` |
| `--jarvis-glacier` | `#7FB8D8` |
| `--jarvis-ink` | `#1A1A1A` |
| `--jarvis-ink-2` | `#5C5C5C` |
| `--jarvis-line` | `#E5E5E5` |
| `--jarvis-space` | `16px` |
| `--jarvis-radius` | `12px` |

## 3. 官网/宣传物料骨架

`design/site/index.html` 是骨架页：品牌锁文标题、能力区块占位、支持入口
占位、页脚。只做本地预览（直接打开文件或本地静态服务），不发布、不接
收款、不写价格；销售文案与投放等 W9 定稿后另行替换占位。其内嵌旧
`--jarvis-*` 值为 §2 冻结值，骨架正式制作时改走 ui2 权威变量。
