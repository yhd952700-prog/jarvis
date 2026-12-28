# DISPATCH-CHECK-E 2026-12-27

派活残留影子/隐形/一致性形状；dispatch a-d 已判定面未重做。
判定仍归唯一权威 `src/common/dispatch_value.py`，影子折叠委托
`principal_names.shadow_fold_text`，secret 形状委托
`session_value.secret_shaped_text`。

真缺陷与修复：
1. 影子词表藏真值：全角/ZWSP `sensitive` 降级 internal、全角
   `completed` 永不结算（claim 永活）、全角审批状态第二拼写。
   现影子折叠读真值，纯标点状态结算 failed，影子 running 仍保活。
2. 影子键绕过：影子 `human_hold`/`hidden`/`space_id`/`assignee.id`/
   `wake_id`/`claimed`/`run_id`/`content` 被忽略。现已知字段影子
   拼写同判，exact+影子冲突 fail-closed（member 拒绝、task 保 hold）。
3. 文本骑行：exact/空格/分隔拆分 secret、非字符、隐形填充、纯标点
   照进派活文本/成员名/视图。现同判读空，NFKC+Zs 收敛一身份，
   café/★ 合法面保留。
4. verdict/spec/overflow 影子：影子 level/channel/id 不可见，影子
   重复 overflow 双行。现规范判定、首行胜去重。
5. evil int 钩子与无界扫描：cap/count/status 子类钩子，depends
   20000 项 O(n^2) 约 8 秒、overflow 20000 约 5 秒。现 exact int，
   depends 扫描 10000/输出 1000，overflow 扫描 10000。

验证：守卫先红 5 后绿 5；窄回归 dispatch 五批+delegate-d
30 passed（--noconftest 高载标注，终态以 CI 为准）。
存量坏行不回写不删。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号派活。
