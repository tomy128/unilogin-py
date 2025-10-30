"""
测试异常处理
"""


from unilogin.core.exceptions import (
    AuthError,
    ConfigError,
    InvalidTokenError,
    NetworkError,
    ProviderError,
    ProviderNotFoundError,
    RateLimitError,
    UniLoginError,
    ValidationError,
    create_exception,
)


class TestUniLoginError:
    """测试基础异常类"""

    def test_create_base_error(self):
        """测试创建基础异常"""
        error = UniLoginError("测试错误")
        assert str(error) == "测试错误"
        assert error.message == "测试错误"
        assert error.error_code is None
        assert error.details is None

    def test_create_error_with_code_and_details(self):
        """测试创建带错误码和详情的异常"""
        error = UniLoginError(
            "测试错误", error_code="TEST_ERROR", details={"key": "value"}
        )
        assert str(error) == "测试错误"
        assert error.message == "测试错误"
        assert error.error_code == "TEST_ERROR"
        assert error.details == {"key": "value"}


class TestAuthError:
    """测试认证异常"""

    def test_create_auth_error(self):
        """测试创建认证异常"""
        error = AuthError("认证失败")
        assert str(error) == "认证失败"
        assert isinstance(error, UniLoginError)

    def test_invalid_token_error(self):
        """测试无效令牌异常"""
        error = InvalidTokenError("令牌无效")
        assert str(error) == "令牌无效"
        assert isinstance(error, AuthError)
        assert isinstance(error, UniLoginError)


class TestConfigError:
    """测试配置异常"""

    def test_create_config_error(self):
        """测试创建配置异常"""
        error = ConfigError("配置错误")
        assert str(error) == "配置错误"
        assert isinstance(error, UniLoginError)


class TestNetworkError:
    """测试网络异常"""

    def test_create_network_error(self):
        """测试创建网络异常"""
        error = NetworkError("网络错误")
        assert str(error) == "网络错误"
        assert isinstance(error, UniLoginError)

    def test_rate_limit_error(self):
        """测试限流异常"""
        error = RateLimitError("请求过于频繁", retry_after=60)
        assert str(error) == "请求过于频繁"
        assert error.retry_after == 60
        assert isinstance(error, NetworkError)
        assert isinstance(error, UniLoginError)


class TestProviderError:
    """测试 Provider 异常"""

    def test_provider_not_found_error(self):
        """测试 Provider 未找到异常"""
        error = ProviderNotFoundError("github")
        assert "github" in str(error)
        assert isinstance(error, UniLoginError)

    def test_provider_error(self):
        """测试 Provider 异常"""
        error = ProviderError("Provider 错误")
        assert str(error) == "Provider 错误"
        assert isinstance(error, UniLoginError)


class TestValidationError:
    """测试验证异常"""

    def test_create_validation_error(self):
        """测试创建验证异常"""
        error = ValidationError("验证失败")
        assert str(error) == "验证失败"
        assert isinstance(error, UniLoginError)


class TestCreateException:
    """测试异常创建函数"""

    def test_create_known_exception(self):
        """测试创建已知异常"""
        error = create_exception("AuthError", "认证失败")
        assert isinstance(error, AuthError)
        assert str(error) == "认证失败"

    def test_create_exception_with_kwargs(self):
        """测试创建带参数的异常"""
        error = create_exception("RateLimitError", "请求过于频繁", retry_after=60)
        assert isinstance(error, RateLimitError)
        assert str(error) == "请求过于频繁"
        assert error.retry_after == 60

    def test_create_unknown_exception(self):
        """测试创建未知异常"""
        error = create_exception("UnknownError", "未知错误")
        assert isinstance(error, UniLoginError)
        assert str(error) == "未知错误"

    def test_create_exception_with_details(self):
        """测试创建带详情的异常"""
        error = create_exception(
            "ConfigError",
            "配置错误",
            error_code="CONFIG_INVALID",
            details={"field": "client_id"},
        )
        assert isinstance(error, ConfigError)
        assert str(error) == "配置错误"
        assert error.error_code == "CONFIG_INVALID"
        assert error.details == {"field": "client_id"}
