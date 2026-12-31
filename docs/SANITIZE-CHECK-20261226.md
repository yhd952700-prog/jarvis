# SANITIZE-CHECK 20261226
清洗面形状判定唯一权威 `src/common/sanitize_value.py`（judged_text/only_true/windows_reserved）。
- safe_file_name：容器/bytes/bool 不 repr 骑行读 fallback；fallback 同样清洗，穿越/容器/空读 item；guard 只有真 True；TS verdict units/旗标形状判定，坏 verdict fail-closed。int 数字名契约保留。
- display：sanitize_user_copy/public_error_text 容器不 repr；user_facing_detail 嵌套 dict/list/tuple 递归清洗文案字段，code 等机器字段保留。
- input_sanitizer 四 guard：detect 坏形状标 invalid_type 不崩不读干净；sanitize/encode 坏形状读空；sanitize_html level 只认枚举/精确串否则 STRICT；sanitize_filename Windows 保留名加 _、尾点空格剥离；is_safe_filename 保留名判不安全；safe_join 坏形状读 None。
残留：存量坏行不回写（删数据待 Hughes 批）；nh3 本机未装 html 运行时未验（fail-closed 已实证，validation-check 登记）。
