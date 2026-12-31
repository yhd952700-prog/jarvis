# ICON-CHECK 20261226 图标核查

范围：favicon/PWA manifest 图标、tray 五状态/app/桌宠 ICO、
打包携带（stage_payload._write_ico + 安装必备清单五面）。

## 已查一致（未重做）
- manifest icon-192/icon-512 双入口在位、尺寸与声明一致、逐字相同
  （asset-check 已钉）；sw 预缓存含 manifest+双图标，push icon/badge
  指 /ui2/icons/icon-192.png 在位。
- 八个仓内 ICO（assets/jarvis、packaging/jarvis-app、xiaotie、
  tray idle/working/waiting/error/stopped）均合法：7 档
  16/20/24/32/48/64/256 PNG 帧、偏移不越界。
- copy_ui2_workbench 必备清单含 manifest+双图标（asset-check）。

## 真缺陷与修复
1. `_write_ico` 源缺失静默 return False：stage_payload 与
   build_release 两条出包路只少打一行日志照样出包，装完快捷方式/
   开始菜单/卸载图标（installer 三处全指 assets/jarvis.ico）断链
   无人知；源损坏（截断/非 ICO）更原样拷进安装树。现缺失/过短/
   非 ICO/帧越界一律 SystemExit 拒绝出包。
2. 安装必备清单五面（diagnostics 单一来源、Install-Jarvis.ps1、
   NSI、ISS、stage_payload 哈希清单）不含任何图标：装后自检与
   哈希比对都拦不住图标缺失。现五面同加十件（assets/jarvis.ico、
   PWA manifest+icon-192/512、xiaotie、tray 五状态），25→35 项，
   配套计数/假根同步（pack_sbom、hash_check、console_retirement）。

## 验证
守卫 tests/test_icon_check_guard.py 先红 3 后绿 5；回归
icon+installer_required+console_retirement+asset 共 56 passed
（--noconftest 主机高载如实标注，终态以 CI 为准）。
hash_check 10 红为 --noconftest 下 go-engine 二进制缺失的环境面
（sha256 fail-closed），假根 35/35 与清单逐项一致已另行核对。

## 登记残留（待 workbench-ui 单例负责人，fix-e 在途未碰界面文件）
- manifest maskable purpose 与 any 共用 icon-512.png 全幅图：
  主体 bbox 407x445，21332/94765 主体像素在 maskable 80% 安全圆
  外，安卓圆形/圆角裁切会切吉祥物（旧 console 有真 maskable
  64% 口径，ui2 回退同文件）。应生成 icon-512-maskable.png
  （主体缩进安全圆）双入口+manifest 改指+sw 预缓存配套。
- ui2-clean/ui2-workbench index.html 无 rel=icon/apple-touch-icon：
  浏览器标签页默认图标、iOS 加主屏用截图。应加
  `<link rel="icon" href="icons/icon-192.png">` 与 apple-touch-icon。
- assets/jarvis.ico 与 packaging/assets/jarvis-app.ico 逐字相同
  两份（asset-check 已登记，既有口径未动）。
- TWA manifest iconUrl=/icon-512.png、maskableIconUrl=
  /icon-512-maskable.png 为模板占位（host example.com），真部署
  时须与实际托管路径对齐。
- 未验：Windows 真机 payload 实装、CI 终态、常驻旧树未含本批。
