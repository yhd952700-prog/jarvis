# SUBTITLE-CHECK 20261227
范围：字幕残留续批；20261226 verdict/契约/文本/双行、video-check extract_subtitles 已判定面未重做。探针只临时目录。
真缺陷（唯一权威 src/common/subtitle_value.py）：ASS override 标签 {\an8}/{\pos} 字面骑行可改位改样式，现剥离；\N/\h 被 SSA 解释，现转真换行/空格；VTT <b>/<v>/<c.red>/时间戳标签字面骑行，现剥离（普通 a < b > c 不变）；payload 含 --> 可伪造 cue 时序，现中性化；双向控制符 U+202E 等可 spoof 显示序，现去除（ZWJ/ZWNJ 保）；双行 dual_entry 负/倒置/天文时间照收，现 0<=start<end<=一年；verdict rows 乱序照收产出乱序字幕，现须非降序。网关 segments JSON 文本原 strip 原样，现走 plain_text_or_empty 同权威。
验证：守卫先红4后绿4；窄回归守卫+20261226+dual 10 passed/1红 pysubs2 本机缺失既有（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净。
残留：存量坏行不删；未验 CI/全量 conftest/常驻/Windows/真 pysubs2 序列化/真账号。
