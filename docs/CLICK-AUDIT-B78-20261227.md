# CLICK-AUDIT b78 2026-12-27
- 九页（工作/组织架构/连接模型/设置/连接应用/技能/工具/聊天渠道/保险库）页头大框+大标题去掉，桌面+手机；只留一行返回+面包屑（当前页加粗）+右主按钮（工作/组织架构创建员工，页内已有主按钮的页不重复）+一句说明，内容上提 firstTop 48-80px（b77 标题 top60+标题行）。
- 面包屑串页修复：根因 wrap 把 work 映射 chat 且 cur 与可见页脱钩；现 visibleView() 以 DOM 可见页单源同步，聊天主页隐藏面包屑并清栈，员工点击经 click paint 同步。聊天渠道->聊天实测 crumbDisplay none。
- 聊天页顶部空白：聊天/手机详情面包屑行 display none，chat-top padding 收紧，welcome margin 收紧。
- 全页五看：逻辑（面包屑=内容、主按钮真代理既有入口）、美观（一行页头清爽）、空白（内容上提）、重复（大标题/说明/主按钮去重）、合理（返回+Esc保留）。
- 截图 click-audit-b78/ 九页+聊天+手机三页，overflow 0 pageerror 0；独立查者复点见 journal。
- 未验：真后端账号/满态报错深色英文缩放逐键全点/Windows GPU/Hughes视觉验收。
