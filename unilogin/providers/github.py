"""
GitHub OAuth2 Provider

实现 GitHub OAuth2 登录功能。
"""

from datetime import datetime
from typing import Any, Dict, Optional

from ..core.base_provider import BaseProvider
from ..core.exceptions import AuthError, NetworkError, ProviderError
from ..core.models import Gender, TokenInfo, UserInfo


class GitHubProvider(BaseProvider):
    """GitHub OAuth2 Provider

    实现 GitHub OAuth2 登录流程。

    文档: https://docs.github.com/en/developers/apps/building-oauth-apps/authorizing-oauth-apps
    """

    name = "github"
    default_scope = "user:email"

    # GitHub OAuth2 端点
    AUTH_URL = "https://github.com/login/oauth/authorize"
    TOKEN_URL = "https://github.com/login/oauth/access_token"
    USER_URL = "https://api.github.com/user"
    USER_EMAILS_URL = "https://api.github.com/user/emails"

    def get_auth_url(self, state: Optional[str] = None, **kwargs) -> str:
        """获取 GitHub 授权 URL

        Args:
            state: 状态参数，用于防止 CSRF 攻击
            **kwargs: 其他参数，如 allow_signup

        Returns:
            GitHub 授权 URL
        """
        params = self._build_auth_params(state=state, **kwargs)

        # GitHub 特定参数
        if "allow_signup" not in params:
            params["allow_signup"] = "true"

        return self._build_url(self.AUTH_URL, params)

    def exchange_code(self, code: str, state: Optional[str] = None) -> TokenInfo:
        """使用授权码换取 GitHub 访问令牌

        Args:
            code: GitHub 授权码
            state: 状态参数

        Returns:
            GitHub 令牌信息

        Raises:
            AuthError: 授权失败
        """
        params = self._build_token_params(code)

        try:
            # GitHub 要求 Accept 头为 application/json
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            }

            token_data = self._make_request(
                "POST", self.TOKEN_URL, data=params, headers=headers
            )

            # 检查错误
            if "error" in token_data:
                self._handle_error_response(token_data, "Token exchange")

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
        """获取 GitHub 用户信息

        Args:
            token: GitHub 访问令牌

        Returns:
            标准化的用户信息

        Raises:
            AuthError: 获取用户信息失败
        """
        try:
            headers = self._get_auth_headers(token)

            # 获取用户基本信息
            user_data = self._make_request("GET", self.USER_URL, headers=headers)

            # 检查错误
            if "message" in user_data and "id" not in user_data:
                self._handle_error_response(user_data, "Get user info")

            # 获取用户邮箱信息
            email = user_data.get("email")
            if not email:
                try:
                    emails_data = self._make_request(
                        "GET", self.USER_EMAILS_URL, headers=headers
                    )

                    # 查找主邮箱
                    for email_info in emails_data:
                        if email_info.get("primary", False):
                            email = email_info.get("email")
                            break

                    # 如果没有主邮箱，使用第一个验证的邮箱
                    if not email:
                        for email_info in emails_data:
                            if email_info.get("verified", False):
                                email = email_info.get("email")
                                break

                except Exception:
                    # 忽略邮箱获取失败
                    pass

            # 解析用户信息
            return self._parse_user_response(user_data, email)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to get user info: {str(e)}",
                error_code="USER_INFO_FAILED",
                original_error=e,
            )

    def _parse_token_response(self, token_data: Dict[str, Any]) -> TokenInfo:
        """解析令牌响应

        Args:
            token_data: GitHub 令牌响应数据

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

        # GitHub 令牌通常不会过期，但可能包含 expires_in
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

    def _parse_user_response(
        self, user_data: Dict[str, Any], email: Optional[str] = None
    ) -> UserInfo:
        """解析用户信息响应

        Args:
            user_data: GitHub 用户响应数据
            email: 用户邮箱

        Returns:
            标准化的用户信息
        """
        # 解析创建时间
        created_at = None
        if user_data.get("created_at"):
            try:
                created_at = datetime.fromisoformat(
                    user_data["created_at"].replace("Z", "+00:00")
                )
            except (ValueError, AttributeError):
                pass

        # 解析更新时间
        updated_at = None
        if user_data.get("updated_at"):
            try:
                updated_at = datetime.fromisoformat(
                    user_data["updated_at"].replace("Z", "+00:00")
                )
            except (ValueError, AttributeError):
                pass

        return UserInfo(
            id=str(user_data["id"]),
            nickname=user_data.get("login"),  # 使用 login 作为 nickname
            email=email or user_data.get("email"),
            avatar_url=user_data.get("avatar_url"),
            gender=Gender.UNKNOWN,  # GitHub 不提供性别信息
            location=user_data.get("location"),
            bio=user_data.get("bio"),
            website=user_data.get("blog"),
            provider=self.name,
            provider_user_id=str(user_data["id"]),
            raw_data=user_data,
            created_at=created_at,
            updated_at=updated_at,
        )

    def _handle_error(self, response_data: Dict[str, Any]) -> None:
        """处理 GitHub API 错误响应

        Args:
            response_data: 错误响应数据

        Raises:
            ProviderError: GitHub API 错误
        """
        message = response_data.get("message", "GitHub API 错误")

        raise ProviderError(message, provider=self.name, details=response_data)
