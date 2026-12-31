# DRIVE-CHECK-B 2026-12-27

云盘残留核查（Google Drive / Dropbox / Box）。
判定仍归三唯一权威 `gdrive_value` / `dropbox_value` /
`box_value`；secret 形委托 `redaction.contains_secret`，
dict/JSON 清洗委托 `export_value.clean_export_value`。
守卫 `tests/test_drive_check_b_20261227.py`，探针只
临时目录先实证、先红 4 后绿 5。gdrive/dropbox/box
首批已判定面未重做。

## 真缺陷与修复

1. **evil 子类钩子造 secret**：str 子类 `strip()`
   把 token/query/name 读成 secret 形、list 子类迭代
   造文件行、dict 子类 `get/items` 造状态/kwargs、
   int 子类比较钩子让负 id/巨 page_size 过关。
   现三权威全 exact 类型，钩子永不跑。
2. **secret 形骑行**：secret 形文件名/id/路径/
   query/URL fragment 照进历史与载荷。现 `_clean`
   拒 secret 形；token 与共享密码本体是合法 secret
   单独放行（`allow_secret`）。
3. **raw row 活别名**：`dbx_entries`/`box_entries`
   原样回源行 dict，`api_key` 等 secret 键骑行、
   调用方改行毒化源数据；`dbx/box_dict_value`
   深拷贝照带 secret。现清洗副本（敏感键/secret
   值剥离、exact 容器、深度有界）。
4. **无界**：`gd_files` 行表、`gd_status_entry`
   scopes/visible_bots 无界且去重 O(n²)。现行
   封顶 1000、名单封顶 100、set 去重。
5. **kwargs/JSON**：未知键错误原文回吐 secret 键名；
   json 载荷 evil 容器钩子、200 层深嵌套、secret
   键值照发。现错误中性、json 委托清洗判定且
   清洗有损即拒绝不静默改载荷。

## 验证与残留

- 守卫先红 4 后绿 5；窄回归守卫+gdrive 首批+
  dropbox 首批 12 passed / 7 红，7 红为 stash
  基线同红（`ttl_cache` 默认 ttl 判定与本线无关）；
  box 首批收集错误为稀疏/venv 缺
  `requests_toolbelt`，基线同。`--noconftest`
  高载标注，终态以 CI 为准。ruff F,E9 净。
- 存量坏行读面清洗/跳过不回写不删（Hughes 已批
  删，须备份+清单+CI 绿轮，本线未删数据）。
- 未验：CI 终态、全量 conftest、常驻旧树、
  Windows 真机、真账号/真云盘。
