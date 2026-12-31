# CAPTION-CHECK 20261227

范围：caption 残留面——IG caption（social_value）、WP 媒体 caption
写面（wordpress_value）与读面（excerpt_value.rendered_text）、字幕
caption 文本（subtitle_value）。social/wordpress/excerpt/subtitle
已判定面未重做，探针只临时目录实证。

真缺陷与修复（判定扩各自唯一权威，不另立副本）：
1. IG/WP caption 写面 str 子类 strip 钩子崩且 secret 外抛、evil
   __eq__ 冒充空 caption。现只认 exact str，空只认真 ""。
2. IG caption U+2028/U+2029 行分隔照发；WP caption bidi override
   （U+202E 等）与 Zl/Zp 照发可 spoof 显示序/伪造换行。现拒绝；
   WP 保留 ZWJ/ZWNJ（emoji/波斯文合法 caption）。
3. WP caption 读面 evil dict/str 子类崩 secret 外抛、200 万字无界、
   surrogate/bidi/C1 照进记录。现 plain dict + exact str、100 万字
   封顶、垃圾读空。
4. 字幕文本 C1 控制符、Cf（U+061C/U+2060/U+200B）、Zl/Zp 照骑行；
   嵌套 ASS override 平正则留活块。现 C1 折空格、Cf 剥离
   （ZWJ/ZWNJ 保留）、Zl/Zp 折换行、ASS 括号配平扫描剥离，
   旧平正则删除。

验证：守卫先红 4 后绿 4 passed；窄回归 caption+subtitle 两批+
social 两批 25 passed（--noconftest 高载标注，终态 CI 为准）；
excerpt/wordpress 守卫本机 venv 缺 requests_toolbelt 收集红，
stash 对照同红既有环境。存量坏行不回写不删。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号发布。
