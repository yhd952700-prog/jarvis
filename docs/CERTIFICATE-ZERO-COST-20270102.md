# JARVIS 证书零成本优先评估（2027-01-02）

Hughes 令：第 7 项正式证书 CA 现阶段不批准任何付费证书/CA 购买；先按用途找免费合规方案；免费不合要求才提付费替代（价格/期限/身份/收益）等批准。禁止不可信证书省钱，禁止盲目买贵证书。本评估不购买、不申请、不提交身份资料。

评估维度（每项）：用途匹配 / 身份认证 / 许可证与资格限制 / GitHub Actions 接入 / 正式公开发布适用 / 维护续期成本 / 安装警告与信任限制。

## 结论速览

| 用途 | 免费路线 | 结论 |
|---|---|---|
| 网站/API HTTPS | Let's Encrypt | 采用（有公网域名时）；本地 localhost 不需要 |
| Windows 代码签名（直下 EXE/MSI） | SignPath Foundation | 当前不合格：基线 LICENSE 为专有声明非 OSI、无正式 Release、含专有组件；资格问题先于费用 |
| Windows MSIX 分发 | Microsoft Store 重签 | 采用为首选公开发布路线（免费账号+身份验证+认证审核）；只覆盖 Store 渠道 |
| TUF 更新 | 自管离线密钥 | 采用，不买 CA（见审批第 6 项） |
| 自签名 | 仅开发/内测 | 维持现行内部验证版政策，绝不冒充公众可信 |

付费替代暂不提出购买申请：免费路线中 MSIX/Store 与 Let's Encrypt 已覆盖公开分发与 HTTPS；直下 EXE 签名的缺口是 SignPath 资格（许可证/Release 状态），不是价格问题。资格补齐前若 Hughes 决定直下分发优先，再按令提交付费方案（参考价见文末，仅登记不申请）。

## 1. Let's Encrypt（网站/API HTTPS）

- 用途匹配：DV TLS 证书，浏览器/OS 公开信任；不发 OV/EV、不发代码签名/S-MIME。JARVIS 本地控制台走 localhost 不需要公网证书；将来有公网域名（官网/API/更新源 HTTPS）时适用。
- 身份认证：无身份材料，只需证明域名控制权（HTTP-01 端口 80 / DNS-01 TXT，通配符必须 DNS-01）。
- 许可证/资格：免费，商用允许，无付费层。
- Actions 接入：ACME 客户端（certbot/Caddy 内置）自动化；CI 中只做 staging 演练，生产签发在部署主机跑，不把生产私钥进 CI。
- 公开发布：适用，公开信任无警告。
- 维护/续期：现 90 天，2027-02 起默认 64 天、2028-02 起 45 天；必须自动续期+到期监控（官方已停发到期邮件）。续期失败告警接审批第 10 项渠道。
- 警告/信任：无浏览器警告；DV 不显示组织身份，这一点如实接受。

## 2. SignPath Foundation（Windows 代码签名，免费开源）

- 用途匹配：Authenticode 签名 EXE/MSI，证书主体为 SignPath Foundation，解决直下安装 SmartScreen 未知发布者问题。
- 身份认证：项目审核制；团队成员 GitHub 与 SignPath 均须 MFA；具名 Authors/Reviewers/Approvers；每次发布须具名人工批准（非全自动）。
- 许可证/资格（当前不合格，逐项实查）：
  - 要求 OSI 批准许可证、无商业双许可、每组件皆然、无专有组件（系统库除外）。基线根 LICENSE 现为专有声明（保留一切权利、非开源），与公开仓 MIT 口径不一致——此为资格硬阻塞，且许可证口径本身须 Hughes 裁定，本评估不擅改。
  - 要求项目已以待签形式正式发布且积极维护、下载页有功能说明。当前 Release 为 0（审批第 3 项未到阶段），此项亦未满足。
  - 要求只签自有源码构建的二进制、代码签名政策公开链接、固定署名句。技术上可满足（Actions 构建）。
- Actions 接入：官方 GitHub Action 提交签名请求；产物须 GitHub 托管 runner 构建并先存为 Actions artifact；API token 走 Secrets 最小权限（审批第 5 项安全流程）。
- 公开发布：合格后适用；签名声誉随下载积累，初期仍可能有 SmartScreen 提示。
- 维护/续期：免费；成本是每次发布人工批准与政策维护。
- 警告/信任：公开信任链；主体显示 SignPath Foundation 而非 King Ye/LIUHAO，如实接受。
- 路径：先由 Hughes 裁定许可证口径（MIT 公开 vs 专有）+ 完成首个正式 Release，再申请；申请本身提交项目资料，届时报批。

## 3. Microsoft Store MSIX（免费重签）

- 用途匹配：MSIX 包经 Store 认证后由 Microsoft 重签，用户无 SmartScreen 警告、无需自购证书。只覆盖 Store 渠道；MSI/EXE 上 Store 仍须自签，不在免费范围。
- 身份认证：开发者账号现免费注册（storedeveloper.microsoft.com 流程）；个人账号需政府 ID+自拍验证，公司账号需注册企业；账号类型不可互转，选型须 Hughes 定（身份材料提交属审批事项，未批不提交）。
- 许可证/资格：Store 政策与认证审核（功能可测、受限能力如 runFullTrust 须说明）；免费应用可上架；用 Store  commerce 才有分成，自有支付不分成（以提交时政策为准）。
- Actions 接入：Actions 构建 MSIX 包，提交走 Partner Center（可自动化程度以官方 API 为准，认证审核最长约 3 个工作日）。
- 公开发布：适用且为微软推荐路线；与直下渠道并行不冲突。
- 维护/续期：无证书续期；成本是每次更新过认证审核的时间。
- 警告/信任：无安装警告，信任最高档。
- 前置：MSIX 打包形态与 JARVIS 本地服务/自更新机制的兼容须真机验证（审批第 4 项），未验标 NOT_VERIFIED。

## 4. TUF 更新（自管离线密钥）

- 用途匹配：更新元数据签名信任根在项目自身密钥层级，规范明示不依赖外部 PKI/CA。
- 身份/许可证：无 CA 身份认证；python-tuf 已落地单出口（MIT OR Apache-2.0）。
- Actions 接入：在线角色（timestamp 等）可自动化；root/targets 离线保管（审批第 6 项：Hughes 手写密封、与备份密钥独立、私钥不进仓/日志/Drive 明文/聊天）。
- 公开发布：适用，客户端内置 root 公钥验签；与代码签名互补不替代（TUF 保更新完整性，Authenticode 保安装包发布者信任）。
- 维护：密钥轮换/撤销流程自维护，零费用。
- 警告/信任：无用户警告；信任来自随包公钥，首包信任仍靠分发渠道（Store/SignPath）。

## 5. 自签名（仅开发/内测）

- 现行内部验证版证书与政策见 docs/WINDOWS-SIGNING-ACCEPTANCE.md：不静默导入 Trusted Root、独立工具显示指纹经用户确认导入、卸载只移除自装证书、私钥不进包/仓。
- 公开分发会出现未知发布者/SmartScreen 警告，Store 不接受自签 MSI/EXE；绝不冒充公众可信，正式发布不用自签。

## 付费替代（仅登记参考，未申请购买）

免费路线缺口只剩「直下 EXE/MSI 且 SignPath 资格未补齐」一种情形。届时可选：Azure Artifact Signing 约 $9.99/月（组织限美/加/欧/英，个人限美/加，资格须核）；OV 证书约 $150–300/年（全球，身份验证，声誉积累期仍有提示）；EV 约 $400+/年（2024 后不再即时绕过 SmartScreen，不推荐为此购买）。价格为 2027-01-02 公开资料参考，正式申请时重新核价并按审批第 7 项提交 Hughes 批准。

## 证据与来源（2027-01-02 查）

- Microsoft Learn 代码签名选项（Store MSIX 免费重签、自签仅开发、付费参考价）：https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options
- Microsoft Learn 发布首个 Windows 应用（免费开发者账号、MSIX 不需自签）：https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/publish-first-app
- TUF 规范（信任根不依赖外部 PKI、root 离线）：https://theupdateframework.github.io/specification/draft/
- SignPath Foundation 资格与 Actions 流程（OSI 许可证/已发布/MFA/人工批准/署名）：公开项目接入记录交叉核对，正式申请前以 SignPath 官方条款原文复核。
- Let's Encrypt（免费 DV、90 天→64/45 天、ACME 自动续期、停发到期邮件）：公开资料交叉核对，部署时以官方文档为准。
- 本仓实查：基线根 LICENSE 专有声明（25 行）、Release 0、内部自签政策 docs/WINDOWS-SIGNING-ACCEPTANCE.md。

Skill/工具：security-engineer（资格/信任链/密钥保管核查）+ prove-it-works（本仓 LICENSE 与政策文件实读、公开来源逐项核对、未验项标 NOT_VERIFIED）；工具 browser.search、git、文件实读。未购买、未申请、未提交身份资料。
