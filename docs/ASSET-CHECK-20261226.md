# ASSET-CHECK 20261226 资产核查

范围：前端静态资产（ui2-clean/ui2-workbench 双入口 assets/icons/manifest/sw）、
living3d GLB 与 world.json 布局、rig 吉祥物资产、桌面 tray/pet/ico、
打包携带（stage_payload.copy_ui2_workbench 必备清单）。

## 已查一致（未重做）
- manifest 图标 icon-192/icon-512 双入口在位、PNG 尺寸与声明一致、逐字相同；
  manifest.webmanifest 双入口逐字一致；sw.js 预缓存引用在位。
- 双入口 assets/ 整树逐字一致（43 项 + living3d 59 文件）。
- living3d：world.json 201 fixtures / 54 类型与 furniture 54 GLB 一一对应，
  building L1/L2 在位，全部 GLB 魔数 glTF、无零字节。
- rig-00..14 每目录 accessory/base/eyeL/eyeR/mouth/rig.json 六件齐。
- 桌面 tray 五状态 ico、xiaotie.ico、packaging/assets/jarvis-app.ico 均
  合法 ICO（7 档）；pet 26 PNG 尺寸与文件名一致。

## 真缺陷与修复
出包必备清单只钉 index/sw/manifest/icon-192/rig base：manifest 引用的
icon-512、living-3d.js、living3d world/building/LICENSE/NOTICE 与
54 家具 GLB 缺失时 copy_ui2_workbench 不拦包，装完 PWA 图标/3D 办公室
静默坏。现必备清单补齐上述资产，家具 GLB 按 world.json 类型逐一校验
（不硬编码清单），缺一/布局不可读即 SystemExit 拒绝出包；
build_release Linux 树同走此路。

## 验证
守卫 tests/test_asset_check_guard.py 先红 1 后绿 4（--noconftest，
主机高载如实标注，终态以 CI 为准）。

## 登记残留
- assets/jarvis.ico 与 packaging/assets/jarvis-app.ico 逐字相同两份
  （安装器/快捷方式两出处，既有口径未动）。
- pet 帧 PNG 无代码引用（桌宠资产预留，ARMOR-MASCOT 登记在案）。
- 未验：Windows 真机 payload 实装、CI 终态、常驻旧树未含本批。
