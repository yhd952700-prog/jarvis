"""配置管理器 for Jarvis AI OS.

提供统一的配置加载、验证和优先级管理。
支持以下配置来源（优先级从高到低）:
1. 环境变量
2. .env 文件
3. configs/ 目录下的配置文件
4. 默认值
"""

import os
from pathlib import Path
from typing import Any, Dict

# PyYAML：configs/*.yml 唯一 YAML 解析权威（2026-12-19 全球扩展第九批
# 分片 B 真替换本文件手写双 regex 扁平解析；MIT，pyproject 已声明
# pyyaml>=6.0.1、锁 6.0.3、oss-registry used:yes，logging_config/
# skill_import/gateway 等处同为此权威）。只用 safe_load，绝不 load。

from .common.atomic_write import read_bounded_bytes
from .common.config_value import (
    judged_config_mapping, key_or_none,
    parse_json_config_mapping)
from .common.env_compat import resolve_config_key
from .common.env_file import parse_env_text
from .common.singleton import SingletonMixin

# 项目根由本文件位置推导（src/config_manager.py -> 上级即根），不再写死某一台
# 机器的绝对路径：写死会让 configs/ 与 .env 在其他机器/CI 上永远读不到，
# 静默退化为默认值，属于"配置看起来生效其实没有"的隐患。
project_dir = Path(__file__).resolve().parents[1]
CONFIG_DIR = project_dir / "configs"
ENV_FILE = project_dir / ".env"

# 配置优先级（从高到低）
CONFIG_PRIORITY = [
    "environment_variables",  # 最高优先级
    "env_file",
    "config_files",
    "defaults",  # 最低优先级
]


class ConfigError(Exception):
    """配置错误"""


class ConfigManager(SingletonMixin):
    """配置管理器单例"""

    _instance = None
    _configured = False

    def __init__(self):
        if not self._configured:
            self._configs: Dict[str, Any] = {}
            self._env_configs: Dict[str, Any] = {}
            self._file_configs: Dict[str, Any] = {}
            self._final_config: Dict[str, Any] = {}
            self._validation_schema: Dict[str, Any] = {}
            self._initialize()
            ConfigManager._configured = True

    def _initialize(self):
        """初始化配置管理器"""
        try:
            self._load_env_file()
            self._load_environment_variables()
            self._load_config_files()
            self._apply_legacy_aliases()
            self._merge_configs()
            self._validate_configs()
        except Exception as e:
            # 如果配置加载失败，使用最小化默认配置（不回吐异常原文，
            # reload-check：原文可能带 secret）
            print(f"[ConfigManager] 配置加载警告: {type(e).__name__}")
            self._load_defaults()

    def _apply_legacy_aliases(self):
        """旧名回退：新名优先，旧名作别名（改名兼容，见 common.env_compat）。

        - 环境变量 / .env 键：``LIUHAO_*`` 只有在 ``JARVIS_*`` 对应项未出现
          时才抄一份到新名下；
        - 配置键：``liuhao.*`` 同理抄到 ``jarvis.*`` 名下。
        只补缺失项，绝不覆盖新名已有的值。
        """
        for store in [self._env_configs] + list(self._file_configs.values()):
            if not isinstance(store, dict):
                continue
            for key in list(store.keys()):
                if not isinstance(key, str):
                    continue  # YAML int/bool keys never crash aliasing
                if key.startswith("LIUHAO_"):
                    new_key = "JARVIS_" + key[len("LIUHAO_"):]
                    if new_key not in store and new_key not in os.environ:
                        store[new_key] = store[key]
                elif key.startswith("liuhao."):
                    new_key = "jarvis." + key[len("liuhao."):]
                    if new_key not in store:
                        store[new_key] = store[key]

    def _load_env_file(self):
        """加载 .env 文件（python-dotenv 唯一解析权威，见 common.env_file）"""
        # reload-check-b: a symlinked .env/config file was followed
        # outside the project and loaded as live config.
        if ENV_FILE.exists() and not ENV_FILE.is_symlink() \
                and ENV_FILE.stat().st_size <= 1_048_576:
            try:
                content = read_bounded_bytes(
                    ENV_FILE, 1_048_576).decode('utf-8')
            except (OSError, UnicodeDecodeError):
                return
            self._env_configs.update(parse_env_text(content))

    def _load_environment_variables(self):
        """加载环境变量（优先级高于 .env 文件）"""
        # 获取所有以 JARVIS_ 或相关前缀开头的环境变量
        # 或者项目特定的环境变量
        relevant_vars = [
            'AI_PROVIDER_TYPE', 'AI_PROVIDER_KEY', 'AI_PROVIDER_MODEL',
            'APP_ENV', 'DATABASE_URL', 'LOG_LEVEL', 'METRICS_PERSIST',
            'SECRET_KEY', 'JWT_SECRET'
        ]

        for var in relevant_vars:
            val = os.environ.get(var)
            if val is not None:
                self._env_configs[var] = val

    def _load_config_files(self):
        """加载 configs/ 目录下的配置文件"""
        if not CONFIG_DIR.exists():
            return

        # 加载所有.yml和.json配置文件
        config_files = (sorted(CONFIG_DIR.glob("*.yml"))
                        + sorted(CONFIG_DIR.glob("*.yaml"))
                        + sorted(CONFIG_DIR.glob("*.json")))[:256]
        for config_file in config_files:
            try:
                if config_file.is_symlink() \
                        or config_file.stat().st_size > 1_048_576:
                    continue
                content = read_bounded_bytes(
                    config_file, 1_048_576).decode('utf-8')

                if config_file.suffix == '.json':
                    file_config = parse_json_config_mapping(content)
                    if file_config is None:
                        raise ValueError("JSON 配置判定不通过")
                elif config_file.suffix in ('.yml', '.yaml'):
                    # yaml_value 唯一解析权威：有界/拒别名/拒重复键，
                    # 非映射 fail-closed 跳过该文件，不猜。
                    from .common.yaml_value import parse_yaml_mapping

                    file_config = parse_yaml_mapping(content)

                # 文件名作为键前缀
                file_key = config_file.stem
                self._file_configs[file_key] = file_config
            except Exception as e:
                print(f"[ConfigManager] 加载配置文件 {config_file.name} 失败: {type(e).__name__}")

    def _merge_configs(self):
        """合并配置（优先级：环境变量 > .env > configs > defaults）"""
        # 从低优先级到高优先级合并
        self._configs = {}

        # 1. 默认配置（最低优先级）
        self._configs.update(self._get_defaults())

        # 2. configs/ 目录配置
        self._configs.update(self._file_configs)

        # 2. .env 文件配置
        self._configs.update(self._env_configs)
        # 环境/.env 键为大写（AI_PROVIDER_TYPE），默认/查询键为
        # 小写（ai_provider_type）：补小写别名且环境优先，否则
        # 环境变量看起来生效其实被默认值盖住。
        for key, value in self._env_configs.items():
            if isinstance(key, str) and key.isupper():
                self._configs[key.lower()] = value

        # 3. 环境变量（最高优先级）
        # 这里的 os.environ 已经是最高优先级，无需合并
        # 但我们仍然记录它们以便查询

        self._final_config = dict(self._configs)

    def _get_defaults(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "ai_provider_type": "openai",
            "ai_provider_model": "gpt-4o-mini",
            "ai_provider_key": "",
            "app_env": "development",
            "log_level": "INFO",
            "metrics_persist": "0",
            "temperature": "0.7",
            "max_tokens": "1000",
        }

    def _validate_configs(self):
        """验证配置完整性"""
        required_keys = [
            "ai_provider_type",
            "ai_provider_model",
        ]

        missing = []
        for key in required_keys:
            value = self._final_config.get(key)
            if not isinstance(value, str) or not value.strip():
                missing.append(key)

        if missing:
            raise ConfigError(f"缺少必要配置: {', '.join(missing)}")

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值（新键优先，旧键 ``liuhao.*`` 回退）。"""
        if key_or_none(key) is None:
            return default
        # Judged mapping is already a plain copy with evil values
        # dropped, so the result cannot alias the live config.
        return resolve_config_key(
            judged_config_mapping(self._final_config), key, default)

    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return judged_config_mapping(self._final_config)

    def _load_defaults(self):
        """最小化默认配置（加载/校验失败回落，reload-check 补齐）。"""
        self._configs = self._get_defaults()
        self._final_config = dict(self._configs)

    def reload(self):
        """重新加载配置；返回副本，调用方改动不污染生效配置。"""
        ConfigManager._configured = False
        ConfigManager()
        return self.get_all()

    def __getitem__(self, key: str) -> Any:
        return self.get(key)

    def __contains__(self, key: str) -> bool:
        return key_or_none(key) is not None and key in judged_config_mapping(self._final_config)


# 全局单例实例
_config_manager: ConfigManager = None


def get_config() -> ConfigManager:
    """获取配置管理器单例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def init_config():
    """初始化配置（在应用启动时调用）"""
    global _config_manager
    _config_manager = ConfigManager()
    return _config_manager


# 便捷函数
def get(key: str, default: Any = None) -> Any:
    """快捷方式：获取配置值"""
    return get_config().get(key, default)


def has(key: str) -> bool:
    """快捷方式：检查配置键是否存在"""
    return key in get_config()


# 在导入模块时自动初始化（可选）
# 这会在import时运行init_config()
# 取消下行注释以启用
# init_config()
