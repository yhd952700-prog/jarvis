# QUERY-CHECK-C 2026-12-27 查询核查续批 c

范围：查询残留面——pagination verdict 回填/探针形状、
query_text needle/子类形状、capped_query_terms 容器形状。
query-check-b（offset/词项封顶/query_text/filter_value 形状）、
search b/c/d、pagination-check（外部适配器分页）已判定面未重做。
探针只临时目录先实证全中。判定各归唯一权威
（pagination/query_text/query_value），不另立副本。

## 真缺陷与修复
1. **verdict 回填未判定**：篡改 verdict limit=999999999 照回
   （无界页进 SQL）、offset=-5、paginate page_start=-2 切片
   回绕、total=-3、next_offset=-1、has_more 与事实不一致照收、
   10 万位数字串 int 转换。现 refill 与 staged facts 对账：
   limit/offset/total/page_start/page_len 范围判定、
   has_more/truncated/next_offset 精确对账，垃圾 fail-closed
   （clamp 读 1/0，paginate 中性 RuntimeError）。
2. **探针 evil 钩子**：`_fact` int(value) 跑 evil `__int__`/
   int 子类钩子、容器 repr 进 IPC、10**200000 stringify。
   现 exact int/float/str（≤64）/bool/None，幅度封顶 1e18
   （高于一切调用方 bound，clamp 语义不变）；spec 强转保留
   （" 10 "→10、3.7→3）。caller bound 只认 exact int。
3. **paginate 假行/无界物化**：dict 逐键造行、generator
   list() 无界。现 exact list/tuple only。
4. **query_text 形状**：str 子类 strip 钩子照跑、needle
   容器崩、needle None 读匹配全表、like_escape 十万字照收。
   现 exact str only；垃圾 needle contains=False/find=None
   （空 needle 旧口径保留）；LIKE 字面封顶 10000。
5. **词项容器形状**：dict 键变词项、无界 iterable 挂死扫描、
   str 子类 strip 钩子。现 exact list/tuple/set/frozenset、
   扫描封顶 10000、exact str 项、cap exact int。

## 验证
守卫先红 5 后绿 5；窄回归守卫+pagination/page/dual/spec
23 passed + query-b/sweep/filter-b/search-d 20 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
