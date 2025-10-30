"""
Provider 抽象基类

定义统一的 Provider 接口，所有第三方平台的 Provider 都需要继承此基类。
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from .exceptions import AuthError, ConfigError
from .http_client import HttpClient
from .models import ProviderConfig, TokenInfo, UserInfo


class BaseProvider(ABC):
    """Provider 抽象基类

    定义所有 Provider 必须实现的接口方法。
    """

    # Provider 名称，子类必须设置
    name: str = ""

    # 默认配置
    default_scope: str = ""

    def __init__(self, config: ProviderConfig):
        """初始化 Provider

        Args:
            config: Provider 配置

        Raises:
            ConfigError: 配置错误
        """
        self.config = config
        self.http_client = HttpClient(
            timeout=config.timeout, max_retries=config.max_retries
        )

        # 验证配置
        self._validate_config()

    def _validate_config(self) -> None:
        """验证配置

        Raises:
            ConfigError: 配置错误
        """
        if not self.config.client_id:
            raise ConfigError("client_id is required")

        if not self.config.client_secret:
            raise ConfigError("client_secret is required")

        if not self.config.redirect_uri:
            raise ConfigError("redirect_uri is required")

    @abstractmethod
    def get_auth_url(self, state: Optional[str] = None, **kwargs) -> str:
        """获取授权 URL

        Args:
            state: 状态参数，用于防止 CSRF 攻击
            **kwargs: 其他参数

        Returns:
            授权 URL
        """

    @abstractmethod
    def exchange_code(self, code: str, state: Optional[str] = None) -> TokenInfo:
        """使用授权码换取访问令牌

        Args:
            code: 授权码
            state: 状态参数

        Returns:
            令牌信息

        Raises:
            AuthError: 授权失败
        """

    @abstractmethod
    def get_user_info(self, token: TokenInfo) -> UserInfo:
        """获取用户信息

        Args:
            token: 访问令牌

        Returns:
            用户信息

        Raises:
            AuthError: 获取用户信息失败
        """

    def refresh_token(self, refresh_token: str) -> TokenInfo:
        """刷新访问令牌

        Args:
            refresh_token: 刷新令牌

        Returns:
            新的令牌信息

        Raises:
            AuthError: 刷新令牌失败
            NotImplementedError: 平台不支持刷新令牌
        """
        raise NotImplementedError(f"{self.name} does not support token refresh")

    def revoke_token(self, token: TokenInfo) -> bool:
        """撤销访问令牌

        Args:
            token: 访问令牌

        Returns:
            是否成功撤销

        Raises:
            NotImplementedError: 平台不支持撤销令牌
        """
        raise NotImplementedError(f"{self.name} does not support token revocation")

    def validate_token(self, token: TokenInfo) -> bool:
        """验证令牌有效性

        Args:
            token: 访问令牌

        Returns:
            令牌是否有效
        """
        try:
            # 尝试获取用户信息来验证令牌
            self.get_user_info(token)
            return True
        except Exception:
            return False

    def get_scope(self) -> str:
        """获取权限范围

        Returns:
            权限范围字符串
        """
        return self.config.scope or self.default_scope

    def _build_auth_params(
        self, state: Optional[str] = None, **kwargs
    ) -> Dict[str, Any]:
        """构建授权参数

        Args:
            state: 状态参数
            **kwargs: 其他参数

        Returns:
            授权参数字典
        """
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "response_type": "code",
            "scope": self.get_scope(),
        }

        if state:
            params["state"] = state

        # 添加额外参数
        params.update(self.config.extra_params)
        params.update(kwargs)

        # 过滤空值
        return {k: v for k, v in params.items() if v is not None}

    def _build_token_params(self, code: str) -> Dict[str, Any]:
        """构建令牌交换参数

        Args:
            code: 授权码

        Returns:
            令牌交换参数字典
        """
        return {
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": self.config.redirect_uri,
        }

    def _build_url(self, base_url: str, params: Dict[str, Any]) -> str:
        """构建完整的 URL

        Args:
            base_url: 基础 URL
            params: URL 参数

        Returns:
            完整的 URL
        """
        return self.http_client.build_url(base_url, params=params)

    def _make_request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """发送 HTTP 请求并返回 JSON 响应

        Args:
            method: HTTP 方法
            url: 请求 URL
            params: URL 参数
            data: 表单数据
            json_data: JSON 数据
            headers: 请求头

        Returns:
            JSON 响应数据

        Raises:
            NetworkError: 网络错误
        """
        response = self.http_client.request(
            method=method,
            url=url,
            params=params,
            data=data,
            json_data=json_data,
            headers=headers,
        )
        return response.json()

    def _get_auth_headers(self, token: TokenInfo) -> Dict[str, str]:
        """获取认证头部

        Args:
            token: 访问令牌

        Returns:
            认证头部字典
        """
        return {"Authorization": f"{token.token_type} {token.access_token}"}

    def _handle_error_response(
        self, response_data: Dict[str, Any], context: str = "API request"
    ) -> None:
        """处理错误响应

        Args:
            response_data: 响应数据
            context: 错误上下文

        Raises:
            AuthError: 认证错误
        """
        error = response_data.get("error", "unknown_error")
        error_description = response_data.get("error_description", "")
        error_message = response_data.get("message", "")

        # 构建错误消息
        message_parts = [f"{context} failed"]
        if error_description:
            message_parts.append(error_description)
        elif error_message:
            message_parts.append(error_message)
        elif error:
            message_parts.append(f"Error: {error}")

        raise AuthError(
            ": ".join(message_parts), error_code=error, details=response_data
        )

    def __str__(self) -> str:
        """返回 Provider 字符串表示"""
        return f"{self.__class__.__name__}(name={self.name})"

    def __repr__(self) -> str:
        """返回 Provider 详细表示"""
        return (
            f"{self.__class__.__name__}("
            f"name={self.name}, "
            f"client_id={self.config.client_id[:8]}...)"
        )
