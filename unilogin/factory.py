"""
Provider 工厂模块

提供 Provider 的创建、注册和管理功能。
"""

from typing import Dict, List, Optional, Type

from .core.base_provider import BaseProvider
from .core.exceptions import ConfigError, ProviderNotFoundError
from .core.models import ProviderConfig


class ProviderFactory:
    """Provider 工厂类

    负责管理和创建各种 Provider 实例。
    """

    _providers: Dict[str, Type[BaseProvider]] = {}

    @classmethod
    def register(cls, provider_name: str, provider_class: Type[BaseProvider]) -> None:
        """注册 Provider 类

        Args:
            provider_name: Provider 名称
            provider_class: Provider 类

        Raises:
            ConfigError: Provider 配置错误
        """
        if not issubclass(provider_class, BaseProvider):
            raise ConfigError(
                f"Provider class must inherit from BaseProvider, got {provider_class}"
            )

        cls._providers[provider_name] = provider_class

    @classmethod
    def unregister(cls, provider_name: str) -> None:
        """注销 Provider

        Args:
            provider_name: Provider 名称
        """
        cls._providers.pop(provider_name, None)

    @classmethod
    def create(
        cls, provider_name: str, config: Optional[ProviderConfig] = None, **kwargs
    ) -> BaseProvider:
        """创建 Provider 实例

        Args:
            provider_name: Provider 名称
            config: Provider 配置
            **kwargs: 配置参数，用于创建 ProviderConfig

        Returns:
            Provider 实例

        Raises:
            ProviderNotFoundError: Provider 未找到
            ConfigError: 配置错误
        """
        if provider_name not in cls._providers:
            raise ProviderNotFoundError(provider_name)

        provider_class = cls._providers[provider_name]

        # 如果没有提供配置，从 kwargs 创建
        if config is None:
            if not kwargs:
                raise ConfigError(
                    "Either config or configuration parameters must be provided"
                )

            try:
                config = ProviderConfig(**kwargs)
            except Exception as e:
                raise ConfigError(f"Invalid configuration: {str(e)}") from e

        try:
            return provider_class(config)
        except Exception as e:
            raise ConfigError(
                f"Failed to create provider '{provider_name}': {str(e)}"
            ) from e

    @classmethod
    def list_providers(cls) -> List[str]:
        """获取已注册的 Provider 列表

        Returns:
            Provider 名称列表
        """
        return list(cls._providers.keys())

    @classmethod
    def is_registered(cls, provider_name: str) -> bool:
        """检查 Provider 是否已注册

        Args:
            provider_name: Provider 名称

        Returns:
            是否已注册
        """
        return provider_name in cls._providers

    @classmethod
    def get_provider_class(cls, provider_name: str) -> Type[BaseProvider]:
        """获取 Provider 类

        Args:
            provider_name: Provider 名称

        Returns:
            Provider 类

        Raises:
            ProviderNotFoundError: Provider 未找到
        """
        if provider_name not in cls._providers:
            raise ProviderNotFoundError(provider_name)

        return cls._providers[provider_name]

    @classmethod
    def clear(cls) -> None:
        """清空所有已注册的 Provider"""
        cls._providers.clear()


# 自动注册内置 Provider
def _register_builtin_providers():
    """注册内置 Provider"""
    try:
        from .providers.github import GitHubProvider

        ProviderFactory.register("github", GitHubProvider)
    except ImportError:
        pass

    try:
        from .providers.wechat import WeChatProvider

        ProviderFactory.register("wechat", WeChatProvider)
    except ImportError:
        pass

    try:
        from .providers.qq import QQProvider

        ProviderFactory.register("qq", QQProvider)
    except ImportError:
        pass


# 在模块加载时自动注册内置 Provider
_register_builtin_providers()

# 创建全局工厂实例供测试使用
_factory = ProviderFactory


# 便捷函数
def get_provider(
    provider_name: str, config: Optional[ProviderConfig] = None, **kwargs
) -> BaseProvider:
    """获取 Provider 实例（便捷函数）

    Args:
        provider_name: Provider 名称
        config: Provider 配置
        **kwargs: 配置参数

    Returns:
        Provider 实例

    Raises:
        ProviderNotFoundError: Provider 未找到
        ConfigError: 配置错误

    Examples:
        >>> # 使用配置对象
        >>> config = ProviderConfig(
        ...     client_id="your_client_id",
        ...     client_secret="your_client_secret",
        ...     redirect_uri="http://localhost:8000/callback"
        ... )
        >>> provider = get_provider("github", config)

        >>> # 使用关键字参数
        >>> provider = get_provider(
        ...     "github",
        ...     client_id="your_client_id",
        ...     client_secret="your_client_secret",
        ...     redirect_uri="http://localhost:8000/callback"
        ... )
    """
    return ProviderFactory.create(provider_name, config, **kwargs)


def register_provider(provider_name: str, provider_class: Type[BaseProvider]) -> None:
    """注册 Provider 类（便捷函数）

    Args:
        provider_name: Provider 名称
        provider_class: Provider 类

    Raises:
        ConfigError: Provider 配置错误

    Examples:
        >>> class CustomProvider(BaseProvider):
        ...     # ... 实现必要的方法

        >>> register_provider('custom', CustomProvider)
    """
    ProviderFactory.register(provider_name, provider_class)


def list_providers() -> List[str]:
    """获取已注册的 Provider 列表（便捷函数）

    Returns:
        Provider 名称列表

    Examples:
        >>> providers = list_providers()
        >>> print(providers)
        ['github', 'wechat']
    """
    return ProviderFactory.list_providers()


def unregister_provider(provider_name: str) -> None:
    """注销 Provider（便捷函数）

    Args:
        provider_name: Provider 名称

    Examples:
        >>> unregister_provider("github")
    """
    ProviderFactory.unregister(provider_name)


def is_provider_registered(provider_name: str) -> bool:
    """检查 Provider 是否已注册（便捷函数）

    Args:
        provider_name: Provider 名称

    Returns:
        是否已注册

    Examples:
        >>> if is_provider_registered("github"):
        ...     print("GitHub provider is available")
    """
    return ProviderFactory.is_registered(provider_name)
