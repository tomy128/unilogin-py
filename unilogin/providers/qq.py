"""
QQ OAuth2 Provider

实现 QQ 互联 OAuth2 登录功能。
"""

import re
from typing import Any, Dict, Optional

from ..core.base_provider import BaseProvider
from ..core.exceptions import AuthError, NetworkError
from ..core.models import Gender, TokenInfo, UserInfo


class QQProvider(BaseProvider):
    """QQ OAuth2 Provider

    实现 QQ 互联 OAuth2 登录流程。

    文档: https://wiki.connect.qq.com/oauth2-0%e7%ae%80%e4%bb%8b
    """

    name = "qq"
    default_scope = "get_user_info"

    # QQ 互联 OAuth2 端点
    AUTH_URL = "https://graph.qq.com/oauth2.0/authorize"
    TOKEN_URL = "https://graph.qq.com/oauth2.0/token"
    OPENID_URL = "https://graph.qq.com/oauth2.0/me"
    USER_URL = "https://graph.qq.com/user/get_user_info"

    def get_auth_url(self, state: Optional[str] = None, **kwargs) -> str:
        """获取 QQ 授权 URL

        Args:
            state: 状态参数，用于防止 CSRF 攻击
            **kwargs: 其他参数

        Returns:
            QQ 授权 URL
        """
        params = self._build_auth_params(state=state, **kwargs)

        # QQ 特定参数
        if "display" not in params:
            params["display"] = "pc"  # 显示方式：pc, mobile

        return self._build_url(self.AUTH_URL, params)

    def exchange_code(self, code: str, state: Optional[str] = None) -> TokenInfo:
        """使用授权码换取 QQ 访问令牌

        Args:
            code: QQ 授权码
            state: 状态参数

        Returns:
            QQ 令牌信息

        Raises:
            AuthError: 授权失败
        """
        params = self._build_token_params(code)

        try:
            # QQ 使用 GET 请求获取令牌
            token_data = self._make_request("GET", self.TOKEN_URL, params=params)

            # QQ 返回的是 URL 编码格式，需要解析
            if isinstance(token_data, str):
                token_data = self._parse_query_string(token_data)

            # 检查错误
            if "error" in token_data:
                self._handle_qq_error(token_data, "Token exchange")

            # 解析令牌信息
            return self._parse_token_response(token_data)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to exchange code for token: {str(e)}",
                error_code="TOKEN_EXCHANGE_FAILED",
                original_error=e,
            )

    def get_user_info(self, token: TokenInfo) -> UserInfo:
        """获取 QQ 用户信息

        Args:
            token: QQ 访问令牌

        Returns:
            标准化的用户信息

        Raises:
            AuthError: 获取用户信息失败
        """
        try:
            # 首先获取 OpenID
            openid = self._get_openid(token)

            # 然后获取用户信息
            params = {
                "access_token": token.access_token,
                "oauth_consumer_key": self.config.client_id,
                "openid": openid,
            }

            user_data = self._make_request("GET", self.USER_URL, params=params)

            # 检查错误
            if isinstance(user_data, dict) and user_data.get("ret") != 0:
                self._handle_qq_error(user_data, "Get user info")

            # 解析用户信息
            return self._parse_user_response(user_data, openid)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to get user info: {str(e)}",
                error_code="USER_INFO_FAILED",
                original_error=e,
            )

    def _get_openid(self, token: TokenInfo) -> str:
        """获取用户 OpenID

        Args:
            token: 访问令牌

        Returns:
            用户 OpenID

        Raises:
            AuthError: 获取 OpenID 失败
        """
        try:
            params = {"access_token": token.access_token}
            response = self._make_request("GET", self.OPENID_URL, params=params)

            # QQ 返回 JSONP 格式，需要解析
            if isinstance(response, str):
                # 提取 JSON 部分
                match = re.search(r"callback\(\s*({.*})\s*\);?", response)
                if match:
                    import json

                    response = json.loads(match.group(1))
                else:
                    raise AuthError(
                        "Invalid JSONP response format",
                        error_code="INVALID_RESPONSE_FORMAT",
                    )

            # 检查错误
            if "error" in response:
                self._handle_qq_error(response, "Get OpenID")

            openid = response.get("openid")
            if not openid:
                raise AuthError(
                    "No OpenID in response",
                    error_code="MISSING_OPENID",
                    details=response,
                )

            return openid

        except NetworkError:
            raise
        except Exception as e:
            if isinstance(e, AuthError):
                raise
            raise AuthError(
                f"Failed to get OpenID: {str(e)}",
                error_code="OPENID_FAILED",
                original_error=e,
            )

    def _parse_token_response(self, token_data: Dict[str, Any]) -> TokenInfo:
        """解析令牌响应

        Args:
            token_data: QQ 令牌响应数据

        Returns:
            标准化的令牌信息
        """
        access_token = token_data.get("access_token")
        if not access_token:
            raise AuthError(
                "No access token in response",
                error_code="MISSING_ACCESS_TOKEN",
                details=token_data,
            )

        # 解析过期时间
        expires_in = token_data.get("expires_in")
        if expires_in:
            expires_in = int(expires_in)

        return TokenInfo(
            access_token=access_token,
            token_type=token_data.get("token_type", "Bearer"),
            refresh_token=token_data.get("refresh_token"),
            expires_in=expires_in,
            scope=token_data.get("scope"),
            provider=self.name,
            raw_data=token_data,
        )

    def _parse_user_response(self, user_data: Dict[str, Any], openid: str) -> UserInfo:
        """解析用户信息响应

        Args:
            user_data: QQ 用户响应数据
            openid: 用户 OpenID

        Returns:
            标准化的用户信息
        """
        # QQ 性别映射
        gender_map = {"男": Gender.MALE, "女": Gender.FEMALE}

        # 解析性别
        gender_str = user_data.get("gender", "")
        gender = gender_map.get(gender_str, Gender.UNKNOWN)

        # 构建用户信息
        return UserInfo(
            id=openid,
            nickname=user_data.get("nickname", ""),
            email=None,  # QQ 不提供邮箱信息
            avatar_url=user_data.get("figureurl_qq_2")
            or user_data.get("figureurl_qq_1")
            or user_data.get("figureurl"),
            gender=gender,
            provider=self.name,
            raw_data=user_data,
        )

    def _parse_query_string(self, query_string: str) -> Dict[str, str]:
        """解析查询字符串

        Args:
            query_string: 查询字符串

        Returns:
            解析后的字典
        """
        result = {}
        if query_string:
            for pair in query_string.split("&"):
                if "=" in pair:
                    key, value = pair.split("=", 1)
                    result[key] = value
        return result

    def _handle_qq_error(self, error_data: Dict[str, Any], operation: str) -> None:
        """处理 QQ API 错误

        Args:
            error_data: 错误响应数据
            operation: 操作名称

        Raises:
            AuthError: 认证错误
        """
        # QQ 错误码映射
        error_code = error_data.get("error") or error_data.get("ret")
        error_msg = error_data.get("error_description") or error_data.get(
            "msg", "Unknown error"
        )

        # 常见错误码处理
        if error_code == "invalid_grant":
            raise AuthError(
                f"{operation} failed: Invalid authorization code",
                error_code="INVALID_GRANT",
                details=error_data,
            )
        elif error_code == "invalid_client":
            raise AuthError(
                f"{operation} failed: Invalid client credentials",
                error_code="INVALID_CLIENT",
                details=error_data,
            )
        elif error_code == 100016:  # QQ 特定错误码：access_token 无效
            raise AuthError(
                f"{operation} failed: Invalid access token",
                error_code="INVALID_ACCESS_TOKEN",
                details=error_data,
            )
        else:
            raise AuthError(
                f"{operation} failed: {error_msg}",
                error_code=f"QQ_ERROR_{error_code}",
                details=error_data,
            )

    def refresh_token(self, refresh_token: str) -> TokenInfo:
        """刷新访问令牌

        Args:
            refresh_token: 刷新令牌

        Returns:
            新的令牌信息

        Raises:
            AuthError: 刷新失败
        """
        params = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }

        try:
            token_data = self._make_request("GET", self.TOKEN_URL, params=params)

            # QQ 返回的是 URL 编码格式，需要解析
            if isinstance(token_data, str):
                token_data = self._parse_query_string(token_data)

            # 检查错误
            if "error" in token_data:
                self._handle_qq_error(token_data, "Refresh token")

            return self._parse_token_response(token_data)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to refresh token: {str(e)}",
                error_code="REFRESH_TOKEN_FAILED",
                original_error=e,
            )
