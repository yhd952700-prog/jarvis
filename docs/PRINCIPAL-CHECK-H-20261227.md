# PRINCIPAL-CHECK-H 20261227

主体残留影子/隐形/一致性形状核查。判定仍归唯一权威
`src/common/principal_names.py`；同形折叠表收归该权威
（`shadow_fold_text`），grant/license/mcp/sbom 四份表副本删除、
委托同一判定。bool/privacy 折叠语义不同（拒绝非字符/字段后缀），
保留各自判定。探针只临时目录先实证全中；principal 首批/b/c/d/e/f/g、
human/participant、owner a–h 已判定面未重做。

## 真缺陷与修复

1. **影子 human 前缀**：全角/同形/组合标记/空格拆分 `human:` 拼写
   是第二个主体，`human：role:admin` 绕保留名拒绝照作主体。
   现 normalize 按 squashed 影子判定剥前缀，同一主体。
2. **同形保留拼写**：西里尔同形 `role:`/`principal:`/
   `global_legacy`/`__unassigned__` 照作主体。现影子折叠同判拒绝；
   `is_reserved_role_principal` 同折叠且只判头部有界。
3. **隐形填充身份**：盲文空白/韩文填充符/对象替换符等可见类别
   隐形字照作纯填充名或真实名后缀影子。现拒绝；★/café 保留。
4. **分隔拆分 secret**：`sk-/ <token>`、`sk-|<token>`、`sk-: <token>`
   绕空格拼回扫描进主体。现去分隔符拼写同判。
5. **可见集前缀遮蔽**：已物化集合前 1000 行垃圾/重复遮住其后
   真实主体。现扫描至 10000 行、仅不同有效主体占输出上限；
   生成器拉取仍封 1000（g 批有界拉取不回退）。
6. **无界原始扫描**：兆字节拼写先全串扫不安全字才判长度。
   现原始长度先判。

## 验证

守卫 `tests/test_principal_check_h_20261227.py` 先红 5 后绿 5。
窄回归 principal 全批+grant-g+license-e+mcp-d+sbom-d+owner-h+
bridge-c：76 passed / 13 红+1 error 全为稀疏树缺 sidecar
（stash 基线代表项同红；g 批生成器拉取上界冲突批内修正后绿），
`--noconftest` 高载标注，终态以 CI 为准。ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
