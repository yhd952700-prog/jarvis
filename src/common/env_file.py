""".env / app.env 文件解析唯一权威（全球扩展第十六批分片 B）。

此前同一解析散在五处手写 partition/split("=", 1) + strip 引号：
config_manager._load_env_file、security.app_env_secrets 与
backup.backup_manager 各一份 _env_value_parts、security.jwt_handler
前缀匹配、upgrade.compat._read_app_env/_downgrade_app_env（连引号
与空白都不剥）。手写面实测缺陷：``export KEY=...`` 整行漏认
（SECRET_KEY 不注入不迁移、备份抽取漏掉 DPAPI 密文、JWT 明文
不迁移）、行内注释并入值、strip('"') 剥掉值首尾全部引号字符
（''a'' 变 a）、未闭合引号被当合法值、引号包裹的 DPAPI 密文
在 compat 降级检查漏检。

本模块委托 python-dotenv（BSD-3-Clause，pyproject 已直接声明
python-dotenv>=1.0.0、锁 1.2.4、oss-registry used:yes；
desktop/service 的 load_dotenv 同为此权威）为唯一解析实现：

* ``interpolate=False`` 绝不展开 ``${VAR}``——密钥字面保真，
  不把进程环境泄进配置/备份。
* 空白行、注释行、裸键（无 ``=``）、畸形行（未闭合引号等）
  一律按无此行处理（fail-closed），绝不猜值。
* 行级解析供逐行改写面（迁移/备份抽取/降级）保行号；
  全文解析供只读面（配置加载/compat 检查），重复键后者胜
  （与旧 dict 赋值语义一致），多行引号值按 dotenv 语义。
"""

from __future__ import annotations

import io
from typing import Dict, Optional, Tuple

from dotenv import dotenv_values

from .config_value import judged_env_entries, judged_env_text


def parse_env_line(body: str) -> Optional[Tuple[str, str]]:
    """解析单行 ``KEY=value``；无值/注释/畸形返回 ``None``。"""
    # env-check: a multi-line body is not one line; returning
    # only the first entry silently dropped the rest.
    if type(body) is str and ("\n" in body or "\r" in body):
        return None
    judged = judged_env_text(body, line=True)
    if judged is None:
        return None
    values = dotenv_values(stream=io.StringIO(judged), interpolate=False)
    entries = judged_env_entries(
        {k: v for k, v in values.items() if v is not None})
    for key, value in entries.items():
        return key, value
    return None


def parse_env_text(text: str) -> Dict[str, str]:
    """解析整份 env 文本为 dict；裸键/畸形行跳过，重复键后者胜。"""
    judged = judged_env_text(text)
    if judged is None:
        return {}
    values = dotenv_values(stream=io.StringIO(judged), interpolate=False)
    return judged_env_entries(
        {key: value for key, value in values.items() if value is not None})


__all__ = ["parse_env_line", "parse_env_text"]
