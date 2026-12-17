#!/usr/bin/env python3
"""P2(e) ①：EN 浮钮经典态遮挡右栏页签行——把 R5 Fix-C 的 right:340px 规则
从仅未来态（body.jf-on）扩展到两态（body:has(.wb-shell)）。
依据：Wave 3 前端 NOTES ⑦①——经典态右栏同样 324px 几何，EN 开关盖住
未来/经典切换钮（W2 截图同症）；p2e5 探针实测经典态交叠：#jf-switch
988px²、经典钮 725px²、未来钮 175px²。登录页与子页面（无 .wb-shell）
保持右上角不动。只改 console/theme/jarvis-i18n.js 一处。"""
import pathlib
p = pathlib.Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5/console/theme/jarvis-i18n.js')
s = p.read_text()
old_rule = '"@media (min-width:1100px){body.jf-on:has(.wb-shell) .ji18n-switch-login{right:340px}}";'
new_rule = '"@media (min-width:1100px){body:has(.wb-shell) .ji18n-switch-login{right:340px}}";'
assert s.count(old_rule) == 1, f'rule count {s.count(old_rule)}'
s = s.replace(old_rule, new_rule)
old_c = """      /* R5 Fix-C (B-17 ①): 未来主题工作台右栏 324px 玻璃面板顶栏
         （数据 / 我的空间页签）会被右上角 fixed 开关盖住右缘；桌面
         宽度下把开关左移到面板左侧，登录页与子页面（无 .wb-shell）
         保持右上角不动。"""
new_c = """      /* R5 Fix-C (B-17 ①): 未来主题工作台右栏 324px 玻璃面板顶栏
         （数据 / 我的空间页签）会被右上角 fixed 开关盖住右缘；桌面
         宽度下把开关左移到面板左侧，登录页与子页面（无 .wb-shell）
         保持右上角不动。
         Wave 4 P2(e) ①：经典态右栏同样 324px 几何，EN 开关盖住
         未来/经典切换钮（p2e5 实测交叠 #jf-switch 988px²、
         经典钮 725px²、未来钮 175px²；W2 截图同症）——规则去
         jf-on 限定，两态同治。"""
assert s.count(old_c) == 1, f'comment count {s.count(old_c)}'
s = s.replace(old_c, new_c)
p.write_text(s)
print('p2e edit applied: rule + comment')
