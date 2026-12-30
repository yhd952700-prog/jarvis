# PATROL langcodes 真装真跑 2026-12-29（线6巡逻接管51）

认账三问：库层真接通（单出口+直接依赖），判定 0 篇；日常入口
未接、SBOM 未再生，半成品不算完成、不算还账。贸易只是其中
要干的活，不单列核心。门槛满分（总评/单题/维度 100）本批未达。

- 成熟代码：langcodes 3.5.2，MIT（隔离 target wheel 内
  LICENSE 原文已读，Copyright (C) 2021 Robyn Speer）。此前零
  直接依赖、src 零 langcodes、无 BCP 47 标签解析/规范化权威；
  语言识别仍 py3langid（language_detect）、本地化格式仍 Babel
  （locale_format），不双权威。本轮弃选 anyascii（转写与
  slugify/pinyin/kana 窄权威重叠，此前已弃）、tinytag（与
  audio_value 重叠）。
- 单出口 `src/common/language_tag.py`：标签规范化+子标签拆分
  （standardized/language/script/territory/variants/extensions/
  private_use），fail-closed（非 str、空、>64 字符、首尾空白/
  控制字符、解析失败、is_valid 为假全回 None）；不暴露
  maximize 猜测子标签（x-twain 不冒充 x-twain-Latn-US）。
- 真跑：守卫先红（模块缺失）后绿 3 passed（--noconftest
  标注）；盲抽 seed20261229 随机 50 组标签与库直出一致；
  ruff F,E9 见 journal。
- 同批带锁：uv lock 与 requirements 按文件头命令再生，
  见 journal 实测。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
日常入口、SBOM 再生、公开同步。
