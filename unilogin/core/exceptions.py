"""
异常处理模块

定义统一的异常体系，提供清晰的错误信息和错误分类。
"""

from typing import Any, Dict, Optional


class UniLoginError(Exception):
    """unilogin 基础异常类

    所有 unilogin 相关异常的基类。
    """

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
    ):
        """初始化异常

        Args:
            message: 错误消息
            error_code: 错误代码
            details: 错误详情
            original_error: 原始异常
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details
        self.original_error = original_error

    def __str__(self) -> str:
        """返回异常字符串表示"""
        return self.message

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "error_code": self.error_code,
            "details": self.details,
        }


class AuthError(UniLoginError):
    """认证相关异常

    包括授权失败、令牌无效等认证相关错误。
    """


class ConfigError(UniLoginError):
    """配置相关异常

    包括配置缺失、配置格式错误等配置相关错误。
    """


class NetworkError(UniLoginError):
    """网络相关异常

    包括网络连接失败、请求超时等网络相关错误。
    """

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_text: Optional[str] = None,
        **kwargs,
    ):
        """初始化网络异常

        Args:
            message: 错误消息
            status_code: HTTP状态码
            response_text: 响应内容
            **kwargs: 其他参数
        """
        super().__init__(message, **kwargs)
        self.status_code = status_code
        self.response_text = response_text

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        result.update(
            {
                "status_code": self.status_code,
                "response_text": self.response_text,
            }
        )
        return result


class ProviderNotFoundError(UniLoginError):
    """Provider 未找到异常

    当请求的 Provider 不存在时抛出。
    """

    def __init__(self, provider_name: str):
        """初始化 Provider 未找到异常

        Args:
            provider_name: Provider 名称
        """
        message = f"Provider '{provider_name}' not found"
        super().__init__(message, error_code="PROVIDER_NOT_FOUND")
        self.provider_name = provider_name


class InvalidTokenError(AuthError):
    """无效令牌异常

    当令牌无效、过期或格式错误时抛出。
    """

    def __init__(
        self,
        message: str = None,
        token_type: str = "access_token",
        reason: Optional[str] = None,
    ):
        """初始化无效令牌异常

        Args:
            message: 错误消息（如果提供，直接使用）
            token_type: 令牌类型
            reason: 无效原因
        """
        if message is None:
            message = f"Invalid {token_type}"
            if reason:
                message += f": {reason}"

        super().__init__(
            message,
            error_code="INVALID_TOKEN",
            details=(
                {"token_type": token_type, "reason": reason}
                if message is None
                else None
            ),
        )
        self.token_type = token_type if message is None else None
        self.reason = reason if message is None else None


class RateLimitError(NetworkError):
    """速率限制异常

    当请求频率超过限制时抛出。
    """

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None,
        **kwargs,
    ):
        """初始化速率限制异常

        Args:
            message: 错误消息
            retry_after: 重试等待时间（秒）
            **kwargs: 其他参数
        """
        super().__init__(message, error_code="RATE_LIMIT_EXCEEDED", **kwargs)
        self.retry_after = retry_after

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        result["retry_after"] = self.retry_after
        return result


class ValidationError(UniLoginError):
    """数据验证异常

    当数据验证失败时抛出。
    """

    def __init__(
        self,
        message: str = None,
        field: str = None,
        value: Any = None,
        reason: str = None,
    ):
        """初始化验证异常

        Args:
            message: 错误消息（如果提供，直接使用）
            field: 字段名
            value: 字段值
            reason: 验证失败原因
        """
        if message is None and field and reason:
            message = f"Validation failed for field '{field}': {reason}"
        elif message is None:
            message = "Validation failed"

        super().__init__(
            message,
            error_code="VALIDATION_ERROR",
            details=(
                {"field": field, "value": value, "reason": reason}
                if field and reason
                else None
            ),
        )
        self.field = field
        self.value = value
        self.reason = reason


class ProviderError(UniLoginError):
    """Provider 特定异常

    当 Provider 返回特定错误时抛出。
    """

    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        provider_error_code: Optional[str] = None,
        **kwargs,
    ):
        """初始化 Provider 异常

        Args:
            message: 错误消息
            provider: Provider 名称
            provider_error_code: Provider 特定错误代码
            **kwargs: 其他参数
        """
        super().__init__(message, error_code="PROVIDER_ERROR", **kwargs)
        self.provider = provider
        self.provider_error_code = provider_error_code

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        result = super().to_dict()
        result.update(
            {
                "provider": self.provider,
                "provider_error_code": self.provider_error_code,
            }
        )
        return result


# 异常映射表，用于根据错误类型快速创建异常
EXCEPTION_MAP = {
    "AuthError": AuthError,
    "ConfigError": ConfigError,
    "NetworkError": NetworkError,
    "ProviderNotFoundError": ProviderNotFoundError,
    "InvalidTokenError": InvalidTokenError,
    "RateLimitError": RateLimitError,
    "ValidationError": ValidationError,
    "ProviderError": ProviderError,
    "auth_error": AuthError,
    "config_error": ConfigError,
    "network_error": NetworkError,
    "provider_not_found": ProviderNotFoundError,
    "invalid_token": InvalidTokenError,
    "rate_limit": RateLimitError,
    "validation_error": ValidationError,
    "provider_error": ProviderError,
}


def create_exception(error_type: str, message: str, **kwargs) -> UniLoginError:
    """创建异常实例

    Args:
        error_type: 异常类型
        message: 错误消息
        **kwargs: 其他参数

    Returns:
        异常实例
    """
    exception_class = EXCEPTION_MAP.get(error_type, UniLoginError)
    return exception_class(message, **kwargs)
