# JARVIS Muse 工具自动识别、自动调用与技能自动路由

生效：2026-12-31 Hughes 令。安装不等于可用；只有实测调用通过的工具才标可用。
配套文件：JARVIS-MUSE-TOOL-INVENTORY.md（盘点）、JARVIS-MUSE-SKILL-CATALOG.md（16技能）、JARVIS-MUSE-CAPABILITY-TESTS.md（实测记录）。

## 一、工具五态（每次任务启动先核，状态以实测为准）

| 状态 | 定义 | 判定证据 |
|---|---|---|
| 已安装 | 本机或 CI 环境存在该工具 | command -v / workflow 声明 |
| 已接入 Muse | Muse 能发现并能发起调用（CLI/MCP/连接器/技能目录） | 技能目录 ls、连接器清单 |
| 有权限调用 | 当前授权范围内可执行，不触发审批边界 | 权限分级表（第五节） |
| 实测可用 | 已安全实测调用一次并拿到真实结果 | 版本输出/真实查询结果留证 |
| 当前不可用 | 缺失、被禁、被安全门拦、或未实测 | 标 NOT_VERIFIED 并写备用路线 |

2026-12-31 实测快照（本机）：
- 实测可用：git 2.43.0、gh 2.102.0（已登录，gh run list 查 CI 成功）、rg 14.1.0、jq 1.7、python3 3.12.3（sqlite3 3.45.1）、node v24.22.1/npm、tools-venv ruff 0.17.5、pytest 9.2.0、文件系统、终端 Shell、定时任务、Agent 通信、长期状态文件。
- 部分可用：浏览器（主线 live 浏览器；子代理仅 browser.search/open 文本，不得冒充 live 操作）、DB 客户端（python sqlite3；Postgres 等走 CI 服务容器）、MCP/连接器（GitHub/Gmail/Drive 等按连接状态核）、Docker CI（GitHub Actions hosted runner，PR48 run 53004907392 待终态）。
- 当前不可用（本机缺失，走 Actions 或登记缺口，不在本机乱装，配额 91%）：fd、yq、uv、actionlint、zizmor、gitleaks、syft、grype、mypy、playwright CLI。
- 禁止使用：本机 Docker/Podman（Hughes 禁装）、正式服务直切、旧仓破坏性操作（审批边界）。

新工具或新技能加入时：先安全实测一次（版本+最小真实调用），更新本表五态与第三节路由行，再投入路线使用。只安装未实测 = 当前不可用。

## 二、技能自动路由九步（接任务即执行，不等 Hughes 指定工具）

1. 分析任务类型（Git/CI/依赖/测试/Docker/安全/DB/Agent评测/可靠性/开源复用/前端/发布/纠错/质量/调度）。
2. 查询技能目录：16 专业技能在 ~/workspace/custom-skills/（见 SKILL-CATALOG），另有 pstack poteto-mode、Ponytail、Superpowers 家族。
3. 找到对应专业技能；注意 disable-model-invocation:true 的技能不会自动触发，必须在简报第一行点名路由并读其 SKILL.md（89/602 教训）。
4. 加载技能实际操作规范（读 SKILL.md 全文，不凭名字猜）。
5. 按第三节路由表选择优先工具，核五态；不可用则走备用工具并登记缺口。
6. 检查权限等级（第五节）；越界先停该动作、继续不受影响的工作、报 Hughes 审批。
7. 执行任务；工具优先于纯文字推理，但不为调用而调用（适合、可靠、有权限、无额外费用、不乱改外部数据、有更安全方式则用更安全的）。
8. 验证结果：真跑证据（命令+计数/SHA/run ID/截图），判定和文件存在不算完成。
9. 保存证据：journal/看板/工单记录 skill 名、怎么用、工具真产物、证据位置；交活五报告缺一打回。

多技能组合示例：修 CI = ci-root-cause-analyst + dependency-engineer + test-engineering + quality-guardian；发版 = release-engineer + security-engineer + docker-ci-engineer + quality-guardian；开源还账 = oss-reuse-specialist + 对应领域技能 + quality-guardian 五条件验收。

## 三、任务自动匹配路由表

| 任务类型 | 对应技能 | 优先工具 | 备用工具 | 调用条件 | 权限限制 | 验收方法 |
|---|---|---|---|---|---|---|
| Git 诊断/恢复/基线 | git-recovery-expert + repository-architect | git plumbing（status/log/fsck/bundle） | gh api 查远程 refs | 分支/HEAD/Index 异常、克隆建基线、worktree 保护 | 旧仓只读零写；禁 reset/clean/改写历史；安全门拦停不绕、换 bundle 路线 | HEAD 树文件数/Index 完整/fsck 结果实测留证 |
| GitHub Actions 失败 | ci-root-cause-analyst | gh run list/view、gh api 取 job/step 日志与 artifact | GitHub MCP 连接器 | CI 红、run 终态核查、失败 step 定位 | 最小权限；只推恢复分支；禁自合并 main、禁强推 | run ID + SHA 对照、失败簇根因、32 分片终态 |
| 依赖/环境配套 | dependency-engineer | pyproject/uv.lock 声明核查、CI bootstrap | pip list 本机核（不临时乱装） | collection 报错、模块缺失、版本漂移 | 依赖同批 lock/SBOM/NOTICE；禁无声明临时 pip install | 干净 runner 重建通过、collection 零报错 |
| 测试工程 | test-engineering | pytest（tools-venv 9.2.0）、ruff 0.17.5 | CI 分片真跑 | 新功能/修缺陷/回归 | 禁删测试降断言 skip 造绿 | 真跑命令+通过失败计数、防复发测试 |
| 前端验收 | frontend-integration-engineer | Playwright（CI 内）+ 主线 live 浏览器截图 | 子代理 browser.open 文本（只读核查，不冒充点击验收） | 工作台逐页/按钮/状态检查 | 定版不动、预览不替换定版、宿主切换等 Hughes 批准 | 桌面+移动截图对定版、每键真点记录 |
| 密钥检查 | security-engineer | Gitleaks（Actions 内） | rg 模式扫描（只报位置类型不报值） | 提交前/历史扫描/基线复核 | 密钥值永不入日志聊天仓 | 扫描报告、误报逐类证明 |
| SBOM 生成 | release-engineer + security-engineer | Syft（Actions 内） | 基线既有 SBOM 生成脚本 --check | 依赖变更、发版、Release 对应 | SBOM 与 Release 同批对应 | --check rc0、组件数实测 |
| 漏洞扫描 | security-engineer | Grype（Actions 内） | dependabot 告警核查 | 依赖更新、供应链审查 | 不擅自大版本升级 | 漏洞清单分级、修复或登记 |
| Actions 安全分析 | security-engineer + ci-root-cause-analyst | zizmor/actionlint（Actions 内） | 人工核 workflow 权限/pin | workflow 变更 | actions 全 SHA pin、最小 permissions | 分析报告零高危或逐项证明 |
| Docker/Compose 验证 | docker-ci-engineer | GitHub Actions hosted runner 真启动 | compose config 静态核（不算部署通过） | 容器/健康/持久化/服务间验证 | 本机禁装 Docker/Podman；独立 project name/测试 DB；禁 global prune | 分层结果对应 SHA/run ID/job/日志，QG 查证据 |
| 数据库迁移/恢复 | database-reliability-engineer | alembic + python sqlite3 隔离演练 | CI 服务容器 Postgres | schema 变更、备份恢复、回滚演练 | 禁生产 DB 破坏性测试；不可逆迁移等批准 | 初始化/升级/备份/独立恢复/一致性真跑计数 |
| Agent 能力评测 | agent-evaluation-engineer | 固定真实任务集真跑、DeepEval/promptfoo（单权威） | garak 红队（CI 内真跑） | Agent/Prompt/模型/工具变更 | 验收看真实工具结果与交付物，不看回复文本 | 六维通过率分开计、失败标 xfail 不降标准 |
| 可靠性/故障/压测 | reliability-engineer | 受控故障注入、k6/Locust（CI 内） | 本机隔离进程级演练 | 重启恢复/队列/并发/成本验证 | 受控环境、资源与成本记录 | RTO/恢复/幂等实测数 |
| 开源复用还账 | oss-reuse-specialist | 官方仓/SDK/package 核查、许可证核查 | 学设计独立实现（受限时） | 179 家逐家 A/B/C/D/E 分类交付 | AGPL/GPL/BUSL/闭源不拿代码；保留版权 NOTICE | 五条件真装真跑入口配套推 CI，QG 独立验收 |
| 发布工程 | release-engineer | gh release/PR、Sigstore attestation（CI 内） | 本地构建核查 | 正式包/Release/升级回滚 | 无 Release 直到验收+Hughes 看过；签名证书等批准 | 构建一致性、SBOM 对应、Windows 真机证据 |
| 自我纠错 | self-correction-engineer | 错误知识库四文件、根因登记 | 独立诊断 Agent | 同根因二次失败/三次无进展 | 二改策略三停独立诊断；16 禁 | 根因证据、防复发测试、知识库更新 |
| 独立质量审查 | quality-guardian | git diff/log 实查、测试证据核查 | 复跑关键命令 | 每项交付进集成前 | 不改被审路线业务代码；P0/P1 阻断权 | 审查日志、SHA 对应测试证据、返工闭环 |
| 任务调度 | autonomous-orchestrator | 统一任务池、看板、dispatch-guard claim | journal 盘面日志 | 交活领取下一项、路线空闲 | claim 防撞车；60 分钟无真实动作换人 | 看板执行/待验收/阻塞/空闲数实查 |

## 四、工具使用决策规则

- 适合用工具的真实工作优先用工具，不靠文字推理或重复人工检查冒充。
- 不为调用而调用：任务不适合、工具不可靠、无权限、产生额外费用、会改外部数据、或有更安全方式时，换路线并说明。
- 同一根因失败第二次改策略，第三次停该路径独立诊断；禁止重复同一失败命令碰运气。
- 工具被安全门拦：不绕门、不重复请求同一放行；找合法替代（bundle、Actions runner、API）或标阻塞继续其他工作。

## 五、权限分级

| 等级 | 范围 | 规则 |
|---|---|---|
| L0 只读 | git/gh 查询、rg、文件读、CI 日志、扫描报告读 | 自主调用 |
| L1 隔离开发 | 独立测试环境常规开发工具、基线代码修改、恢复分支提交推送、测试数据创建清理 | 自主授权范围内执行，留证据 |
| L2 需 Hughes 批准 | 删旧仓/worktree/真实工作文件、改写历史、合并 main、切正式宿主/网关/后端、改正式数据、不可逆迁移、轮换影响正式服务密钥、对外发送、付费资源、私有数据上传外部 | 先批后做；等待期间继续不受影响的工作 |
| 禁止 | 绕系统安全门、本机装 Docker/Podman、删测试降断言造绿、mock 冒充集成、密钥入仓入日志 | 任何情况不做 |

## 六、每工具安全实测记录（2026-12-31 本轮）

| 工具 | 版本 | 位置 | Muse 能发现 | 能调用 | 权限 | 实测结果 | 对应技能 | 失败原因 |
|---|---|---|---|---|---|---|---|---|
| git | 2.43.0 | /usr/bin/git | 是 | 是 | L0/L1 | 基线分支 recovery/ci-root-cause-20261231、HEAD 04d965f4 实查 | git-recovery-expert | 无 |
| gh | 2.102.0 | /usr/bin/gh | 是 | 是 | L0/L1 | 已登录，gh run list 查 CI 成功（前轮实测） | ci-root-cause-analyst | 无 |
| rg | 14.1.0 | /usr/bin/rg | 是 | 是 | L0 | 版本实测 | security-engineer 等 | 无 |
| jq | 1.7 | /usr/bin/jq | 是 | 是 | L0 | 版本实测 | dependency-engineer | 无 |
| python3 | 3.12.3 | /usr/bin/python3 | 是 | 是 | L0/L1 | sqlite3 3.45.1 实测 | database-reliability-engineer | 无 |
| node/npm | v24.22.1 | /usr/bin/node | 是 | 是 | L0/L1 | 版本实测 | frontend-integration-engineer | 无 |
| ruff | 0.17.5 | tools-venv | 是 | 是 | L0/L1 | 版本实测 | test-engineering | 无 |
| pytest | 9.2.0 | tools-venv | 是 | 是 | L1 | 版本实测；全量真跑走 CI 分片 | test-engineering | 本机 conftest OOM 已登记，CI 终验 |
| fd/yq/uv/actionlint/zizmor/gitleaks/syft/grype/mypy/playwright | - | 本机缺失 | 是（知缺失） | 否 | - | NOT_VERIFIED | 对应 F/G 线 | 本机未装，走 Actions 验证，缺口同批补 |
| docker/podman | - | 本机缺失且禁装 | 是 | 否 | 禁止 | NOT_VERIFIED 本机；Actions 真验证待终态 | docker-ci-engineer | Hughes 决策统一 Actions |

## 七、投入 A–J：派单简报路由行（强制模板）

每份派单简报第一行写死，无此段不许 spawn：

Skill路由：任务类型对应技能（读 ~/workspace/custom-skills/<技能>/SKILL.md）+ pstack poteto-mode prove-it-works + Ponytail + Superpowers verification；工具按 JARVIS-MUSE-TOOL-ROUTING.md 路由表选优先工具，核五态，不可用走备用并登记；交活报 skill 怎么用 + 工具真产物 + 证据位置，五报告缺一打回。

路线对照：A git-recovery-expert/repository-architect；B git-recovery-expert；C ci-root-cause-analyst+test-engineering；D docker-ci-engineer；E frontend-integration-engineer；F dependency-engineer+ci-root-cause-analyst；G security-engineer；H database-reliability-engineer；I agent-evaluation-engineer；J reliability-engineer；全线 quality-guardian 独立审查 + self-correction-engineer 纠错 + autonomous-orchestrator 调度；179 还账 oss-reuse-specialist。
