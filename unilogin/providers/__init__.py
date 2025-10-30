"""
unilogin providers 模块

包含各个第三方平台的 OAuth2 Provider 实现。
"""

from .github import GitHubProvider
from .wechat import WeChatProvider

__all__ = [
    "GitHubProvider",
    "WeChatProvider",
]
