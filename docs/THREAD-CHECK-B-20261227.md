# THREAD-CHECK-B 2026-12-27

范围：话题残留面——共享话题 owner 判定、list/get 一致性、
存量 thread_id/created_at 排序、stats principal 键、owner
归一扫描。share-check/thread-check 已判定面未重做，探针只
临时目录先实证全中。判定扩唯一权威 `src/common/chat_value.py`
（`shared_owner_or_none`，主体判定委托 `principal_names`，
secret 形委托 `redaction.contains_secret`）。

同基线竞合核：integration reflog 近 120 头全为现头祖先；
principal-check-f/human-check-b 原提交为 cherry-pick 等价
（range-diff `=`）已在主链，无丢失。

## 真缺陷与修复

1. **垃圾 owner 落盘回吐**：create 只做 normalize 折叠，
   `role:admin`/secret 形/换行/bidi/5000 字 owner 照存照回，
   secret 形 owner 还能用该 secret 作 principal 列出。现
   owner 全判定，垃圾落 `__unassigned__` 隔离区；存量垃圾
   owner 读空、不可见。
2. **list/get 不一致**：存量 `human:alice` 话题 get 可见、
   list 缺席（SQL `owner IN` 不归一）。现变体候选有界扫描
   （10000）+ 可见性复判定，与规范行合并。
3. **幻影话题行**：空格/垃圾 thread_id 列成清洗后 id（甚至
   空 id、条数 0），get 永远够不着。现 list 跳过判定 id
   与存量 id 不一致的行。
4. **垃圾时间置顶**：text/blob/far-future `created_at` 按
   SQLite 类型序排在真实行前、挤占 LIMIT。现判定时间排序
   （非数值/负/超 2100 读 0），`stored_epoch` 同封顶。
5. **stats 键骑行**：`role:`/secret 形 principal_id 原样进
   stats；GROUP BY 无界 fetch。现 `chat_principal_or_none`
   拒 role:/secret 形（复合会话键照常），扫描封顶 10000。
6. **owner 归一无界**：distinct 全量 fetch + 逐值 UPDATE，
   超长垃圾也重写。现有界 10000、只认 text ≤512、只改
   判定通过的 owner。

## 验证

守卫先红 5 后绿 5 passed；窄回归守卫+thread/share/chat/
principal-sweep3 26 passed，participant/human-b/principal-f
13 passed（`--noconftest` 高载标注，终态以 CI 为准；
e11/v10 稀疏树缺 `error_types` 收集失败，既有环境如实）；
ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
