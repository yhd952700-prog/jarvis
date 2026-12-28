# LICENSE-CHECK-E 20261227

许可证残留影子/拆分 secret/evil 键形状；首批/b/c/d、notice
a-e、supply/sbom 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/license_value.py`（secret 形
委托 `session_value.secret_shaped_text`）。

## 真缺陷与修复

1. **影子拼写降级**：全角/西里尔同形/组合标记拼写的
   AGPL、Commons-Clause、CC-BY-NC、BUSL 此前分类 warn
   （不 block），`MIT AND ＡＧＰＬ` 同样降级；全角 MIT 读
   未知。现判定折叠 NFKD+同形+去组合标记（只判不改存量
   文本），影子拼写与原拼写同族同级。
2. **影子身份分裂**：全角/同形组件名绕登记册
   allow/restricted 重叠与 SBOM 重复检查，清单影子许可
   与登记册误报漂移。现 `norm_name`/SBOM 名/清单许可
   比较同折叠判定。
3. **拆分 secret**：空格/NBSP/组合标记拆分 `sk- <token>`
   此前照进名称/理由/吊销 id。现 compact 拼写同判
   secret 拒绝，合法重音正文保留。
4. **吊销影子 id 不匹配**：全角吊销 id 此前匹配不上判定
   ASCII nonce/licensee，反之亦然。现吊销集双拼写判定，
   校验点 `revocation_match` 双向折叠比较。
5. **evil 键/规范重复键**：evil str 子类键（eq 恒真）此前
   可冒充判定键读入，规范化重复键双读。现 exact-str-key
   视图判定，evil/规范重复键整份拒绝；许可证 features
   影子重复拒绝。

## 验证

守卫 `tests/test_license_check_e_guard.py` 先红 5 后绿 5；
窄回归 license 首批/b/c/d/e+oss+notice 四批+scancode
71 passed / 1 红为稀疏树缺 `w4-tools` 目录、stash 基线
同红（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 ScanCode 全仓、正式公钥。
