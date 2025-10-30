"""
unilogin 核心模块

包含基础抽象类、数据模型、异常处理和 HTTP 客户端等核心功能。
"""

from .base_provider import BaseProvider
from .exceptions import (
    AuthError,
    ConfigError,
    InvalidTokenError,
    NetworkError,
    ProviderNotFoundError,
    RateLimitError,
    UniLoginError,
)
from .http_client import HttpClient
from .models import Gender, TokenInfo, UserInfo

__all__ = [
    "BaseProvider",
    "UserInfo",
    "TokenInfo",
    "Gender",
    "UniLoginError",
    "AuthError",
    "ConfigError",
    "NetworkError",
    "ProviderNotFoundError",
    "InvalidTokenError",
    "RateLimitError",
    "HttpClient",
]
