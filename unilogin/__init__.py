"""
unilogin-py: 统一第三方登录 Python SDK

一个框架无关的统一第三方登录 Python SDK，提供简单、一致的多平台 OAuth2 登录集成方案。
"""

__version__ = "0.1.0"
__author__ = "unilogin-py Team"
__email__ = "contact@unilogin-py.com"

from .core.exceptions import (
    AuthError,
    ConfigError,
    InvalidTokenError,
    NetworkError,
    ProviderNotFoundError,
    RateLimitError,
    UniLoginError,
)
from .core.models import Gender, TokenInfo, UserInfo

# 导出主要接口
from .factory import get_provider, list_providers, register_provider

__all__ = [
    # 工厂方法
    "get_provider",
    "register_provider",
    "list_providers",
    # 数据模型
    "UserInfo",
    "TokenInfo",
    "Gender",
    # 异常类
    "UniLoginError",
    "AuthError",
    "ConfigError",
    "NetworkError",
    "ProviderNotFoundError",
    "InvalidTokenError",
    "RateLimitError",
]
