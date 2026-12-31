# IMAGE-REF-CHECK 2026-12-26 图片引用核查

基线 integration `a44c43dd2`。范围：全仓 markdown 720 份的图片引用
（内联 `![alt](src)`、引用式 `![alt][label]`、`<img src>`），相对路径
按引用文件所在目录解析，外部 http/data 只登记不探活，代码块/代码段
示例排除；另核 PWA manifest 图标与 service-worker `/ui2/icons/` 映射。

## 结果：真缺陷 0

- markdown 图片引用 41 条，全部内联式，41/41 目标文件在位；引用式 0、
  `<img>` 0、外部 0、data 0。
- `ui2-clean` / `ui2-workbench` manifest.webmanifest 图标
  （icon-192 / icon-512 any+maskable）文件在位；sw 推送图标
  `/ui2/icons/icon-192.png`、`/ui2/icons/icon-512.png` 映射到
  `ui2-workbench/icons/` 真文件。
- 代码面字符串扩查（html/css/js/ts/json 图片字面量 67 条）逐条分类，
  无真断链：dpi-evidence 报告 json 的 Windows 反斜杠路径目标截图在位；
  `avatar.webp`/`avatar.jpg` 是导出文件名非引用；rig.json `src` 是
  源图名元数据（运行时用同目录 base/eye/mouth 切片）；TWA manifest
  `/icon-512*.png` 是示例 host 部署路径，图标由 generate_pwa_icons
  生成、已有 twa 守卫；release-lock innounp.ico 是发布清单条目。

## 守卫

`tests/test_image_ref_check_20261226.py`：markdown 图片引用必须可达、
引用式标签必须有定义、manifest/sw 图标必须在位。`--noconftest`
主机高载如实标注，终态以 CI 为准。

如实未验：外部图片链接（本仓 markdown 无）、CI 终态、全量 conftest。
