# FILENAME-CHECK 2026-12-26

判定收归新唯一权威 `src/common/filename_value.py`（文本判定委托
`sanitize_value`）；sanitize/validation/path-check 已覆盖面未重做。
探针先实证，接管未 release claim 后落文档/复跑/CAS。

## 真缺陷与修复
1. **新建名分隔符/容器照收**：`_assert_safe_new_name` 对
   `a/b.txt`、反斜杠、DEL、数字/容器/bytes 用 `str()` 骑行，
   `file="false"` 真值跳过可执行后缀查。现单分量判定拒绝，
   file 只有真 False 才按目录口径。
2. **权重文件名穿越**：`_safe_filename` 只取 basename，
   `..\..\evil.gguf`、保留名、非法字符、超长、容器全过，
   错误回显原名。现单分量判定拒绝，错误不回显。
3. **生成名 prefix/扩展名注入**：`generate_safe_filename`
   prefix 穿越与容器骑行，扩展名 CRLF/超长后缀照带。
   现 prefix 只留安全字符，扩展名只认短字母数字后缀，
   危险后缀改 .txt，畸形后缀丢弃。
4. **文档导出名/下载头**：`_filename` 保留名（CON.pdf）、
   超长、容器标题、畸形扩展名照出；`_download` 文件名
   引号/CRLF 直进 Content-Disposition 头注入。现保留名加
   前缀、字节封顶、扩展名判定、头百分号编码。
5. **浏览器下载名**：保留名、尾点尾空格、超长、容器
   `str()` 骑行。现 basename 清洗+保留名加前缀+封顶，
   坏形状读 download。
6. **技能导入文件名**：容器/数字崩或 repr 骑行进错误回显
   （含 CRLF）。现 judged_text 判定，错误回显清洗截断。

## 残留
存量坏名读面不回写（删数据待 Hughes 批）；小红书等外部
平台文件名口径不在本批。
