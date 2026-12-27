# APPROVAL-CHECK-D 2026-12-27 审批核查续批 d

范围：决策审批建单面（`src/gateway/decision_approval.py`）+
host 命令审批残留面（`src/ai/host_command/approval.py`）。
审批中心/闸门呈现（approval-check）、ai-gate 本体（b2）、桌面
绑定（c）、principal/owner 已判定面不重做。探针先实证，存量
坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复

判定扩唯一权威 `src/common/approval_value.py`
（`decision_extra_or_none`/`host_summary_clean`）：

1. **approvers 裸串逐字拆**：`approvers="alice"` 建单成
   a/l/i/c/e 五个审批人。现 `principals_list_or_none`，裸串是
   一个审批人，垃圾整批拒。
2. **extra_inputs 覆盖所见**：可覆盖 title/operation/reason，
   人看到的与 run inputs 不一致；secret 键照进 inputs；非 dict
   崩。现保留键/secret 键/垃圾整批拒，判定副本才落 inputs。
3. **先建 run 后验审批**：审批参数垃圾时 run/step 已建、留孤儿。
   现全部判定（标题/操作/理由/主体/def/space/agent/amount/
   timeout/approvers/extra）在第一次 store 调用前完成。
4. **共享对象假授权**：`request()`/`pending()` 返回内部对象，
   外部改 `status="granted"` 后内存 `consume()` 读 True，改
   summary 可重写指纹。现返回深拷贝。
5. **审计骑行**：篡改 summary 容器 secret 原样进审计 payload。
   现审计面走 `host_summary_clean` 白名单判定，by 判定主体。
6. **legacy 迁移拖垮账本**：一行坏 created_at 启动即
   ledger unreadable；容器 actor/command str() repr 落
   title/submitted_by；状态垃圾照迁。现逐行判定清洗，坏 id
   行跳过且不删 legacy 表（存量坏行不删），坏 summary 的
   granted 行永不匹配真命令。
7. **载入无界/骑行**：summary_json 无界整读、extra secret 键
   留存、reason/decided_by 无界。现 512KiB 有界、白名单清洗、
   理由有界、decided_by 判定主体。
8. **空 persist_path 静默降级**：`""` 变纯内存无持久无审计。
   现拒绝。`decision_status` 容器 id 直达 sqlite 崩，现判定
   读 None。

## 验证

守卫 `tests/test_approval_check_d_20261227.py` 先红 7 后绿
7 passed；回归 host-approval + approval-check + c 共 28 passed，
inbox-triage/approval-push 33 passed / 2 红为稀疏树缺
`ui2-clean/index.html` 既有环境（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行只清洗/跳过不回写不删。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号审批。
