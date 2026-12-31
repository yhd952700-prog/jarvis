# 外贸技能三件套（trade skills）

能力阶段宪章决定 ④ 第五项：三套外贸技能 playbook，先行落地。
每件都是一份 V7 技能包（`SKILL.md` + `scripts/` 入口），走既有
V7 生命周期：`inspect` 预览 → `install` 安装（默认未启用）→
首跑审批 → `run_skill` 运行；SKILL.md 正文在绑定 + 启用后由
`skill_prompt.py` 注入模型调用。

| 技能 | 包 | 入口 | 链路 |
|---|---|---|---|
| 选品询价 | `skills/trade-sourcing/` | `quote` | 筛 1688 页价 → 全成本模型算价 → 报价表 |
| 独立站运营 | `skills/trade-website/` | `audit` | 读产品页快照 → 按 24 表核对 → 改动清单 |
| 社媒获客 | `skills/trade-social/` | `draft` | 给一款产品 → 五平台文案 + 询盘回复要点 |

## 事实依据（改动须主线裁定）

全部引自 `~/MEMORY.md`（行号见各包 SKILL.md）：

- 全成本模型（MEMORY.md:27）：订单固定 ~$98 + 收入 3.5%
  （汇兑 1.5% + 破损/退货 2%）+ 净利 8.25% 香港利得税
  （离岸申报可为 0；1688 价含增值税；EXW 下目的港进口税买家承担）。
- 阶梯 EXW 起价：成本 <$0.10 → ×3.5；$0.10–1.00 → ×2.5；>$1.00 → ×2.0。
- 谈判底线 ~25% 全成本净利率；小单政策（<$500 选 $50 手续费或
  免费周拼单；<$100 只做样品，样品费可抵首单；先全款再发货，无赊账）。
- 24 表规则（MEMORY.md:26）：24/24 可报价；高 MOQ（MOQ 1000）
  只接 OEM 询盘；防晒特证未验不可报价；唇油为备用款。
- 网站结构（MEMORY.md:28）：30 前台展示帖 + 24 定价 SKU +
  长尾页；主图 1920x1280（3:2）。
- 文案只用英文；统一联系方式（WhatsApp 号 / 邮箱 / 网站）不写死在
  仓库里，由环境变量 `JARVIS_TRADE_WHATSAPP` / `JARVIS_TRADE_EMAIL` /
  `JARVIS_TRADE_SITE` 注入（未设时文案用占位符）；网站域名见
  MEMORY.md:16/18/19/64。

## 红线（每件都写死在脚本里）

- 选品询价：只出报价表，绝不发真实询盘、不下单、不花钱。
- 独立站：只读 + 出改动清单，绝不真实改站。
- 社媒获客：只出文案，绝不真实发布、不真实发消息。
- 三件脚本一律纯 stdlib、不联网、不读盘、不写盘；stdin JSON 进、
  stdout JSON 出；网络默认关（`JARVIS_ALLOW_NETWORK=0`）。

## 执行边界（诚实说明）

技能脚本执行目前只支持 Windows（`skill_runtime.py` 非 Windows
分支的 `_launch` 直接拒绝）。本机 Linux 开发机上验证的是两条
真路：① `inspect_path` / `install_from_path`（解析 + 注册全通）；
② 用 `build_command` 拼出的真实 runner 命令直接跑脚本
（stdin/stdout 契约与 Windows 侧完全一致）。Hughes 的 Windows PC
上 install → 审批 → `run_skill` 全链路才完整。

另：包目录里绝不能留 `__pycache__` / `.pyc`——安装器扩展名
白名单会直接拒绝整包（本阶段实测踩过，见 JOURNAL §二）。

## 真机所需（无新增花钱）

- 选品询价：1688 账号（免费注册）读供应商页价；无账号时只能用
  已给的报价跑表，不能现抓页价。发真实询盘/下单不在技能内，
  须 Hughes 另行批准。
- 独立站：WordPress 应用密码（已建，见 TOOLS.md），只读产品页；
  改动清单的执行须人工在 wp-admin 或经审批的 REST 调用另行做。
- 社媒获客：各平台已连接账号；发布与回复须人工或经审批另行做。
- Bot 对话本身需模型 Key（Step 1 的 $5 Key 口径，不在本技能内）。

## 烟测

`tests/test_trade_skills.py`：14 项——三包 inspect 零 unsupported、
三脚本 runner 实跑 fixture（阶梯边界、底线抬价、24 表核对、
五平台文案 + 英文-only 拒绝中文钩子）、三包安装注册默认未启用、
SKILL.md 正文含 playbook 要素。
