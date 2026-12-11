# Jarvis · 贾维斯 视觉规范（E18）

> 状态：内部规范 + 官网骨架本地预览。**未发布**；官网销售页与宣传物料的最终
> 文案/投放等商业化定稿（W9），本文件不定价、不承诺上线时间。
> 品牌锁文：`Jarvis · 贾维斯`（README 头、App.tsx 登录页），绝不改；
> 字面单一来源 `src/brand.json`（见 docs/BRAND-CANON.md）。

## 1. 单一来源

| 角色 | 文件 |
|---|---|
| 设计 token 唯一来源 | `design/tokens.json` |
| 生成器 | `scripts/generate_design_tokens.py`（`--check` 核对漂移） |
| 控制台 token（生成物，禁手改） | `console-src/src/styles/tokens.css` |
| 官网骨架（本地预览，未发布） | `design/site/index.html`（token 块由生成器注入） |

改颜色/字体/间距/圆角只改 `design/tokens.json`，再跑生成器；CI/测试以
`--check` 拦漂移（tests/platform/test_e18_brand_tokens.py）。

## 2. 颜色（单浅色主题，Wave 3 定版）

| token | 值 | 用途 |
|---|---|---|
| `--jarvis-bg` | `#FFFFFF` | 页面底 |
| `--jarvis-card` | `#F5F5F5` | 卡片底 |
| `--jarvis-rail` | `#F5F5F5` | 侧栏底 |
| `--jarvis-accent` | `#E8821E` | 唯一主色：强调/主按钮 |
| `--jarvis-accent-ink` | `#A8540D` | 浅底上的强调文字（对比度达 4.5，E13） |
| `--jarvis-glacier` | `#7FB8D8` | 标志冰川蓝（标志本身珍珠白 + 冰川蓝） |
| `--jarvis-ink` | `#1A1A1A` | 主文字 |
| `--jarvis-ink-2` | `#5C5C5C` | 次文字 |
| `--jarvis-line` | `#E5E5E5` | 分隔线/边框 |

经典/未来双主题为同一浅色下的两种布局，不再是深/浅切换；不得另加第二套
配色或 `!important` 颜色覆盖层。

## 3. 字体 / 间距 / 圆角

- 字体 `--jarvis-font`：系统字体栈（-apple-system / Segoe UI / PingFang SC /
  Hiragino Sans GB / Microsoft YaHei），不引入网络字体。
- 间距基准 `--jarvis-space: 16px`；圆角 `--jarvis-radius: 12px`。

## 4. 组件规范（控制台实测口径）

- 卡片：`--jarvis-card` 底 + `--jarvis-line` 边 + 12px 圆角 + 16px 内边距。
- 主按钮：`--jarvis-accent` 底、白字；次按钮：白底 + `--jarvis-line` 边 +
  `--jarvis-ink` 字；链接/强调文字在浅底上用 `--jarvis-accent-ink`。
- 文字层级只用 ink / ink-2 两档，不新增灰阶 token。
- 对比度以 scripts/a11y_contrast.py 为门禁（27/27 口径），新组合先过它。

## 5. 官网/宣传物料骨架

`design/site/index.html` 是骨架页：品牌锁文标题、能力区块占位、支持入口
占位、页脚。只做本地预览（直接打开文件或本地静态服务），不发布、不接
收款、不写价格；销售文案与投放等 W9 定稿后另行替换占位。
