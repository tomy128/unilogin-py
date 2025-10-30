"""
微信 OAuth2 Provider

实现微信开放平台 OAuth2 登录功能。
"""

from typing import Any, Dict, Optional

from ..core.base_provider import BaseProvider
from ..core.exceptions import AuthError, NetworkError
from ..core.models import Gender, TokenInfo, UserInfo


class WeChatProvider(BaseProvider):
    """微信 OAuth2 Provider

    实现微信开放平台 OAuth2 登录流程。

    文档: https://developers.weixin.qq.com/doc/oplatform/Website_App/WeChat_Login/Wechat_Login.html
    """

    name = "wechat"
    default_scope = "snsapi_login"

    # 微信 OAuth2 端点
    AUTH_URL = "https://open.weixin.qq.com/connect/qrconnect"
    TOKEN_URL = "https://api.weixin.qq.com/sns/oauth2/access_token"
    REFRESH_TOKEN_URL = "https://api.weixin.qq.com/sns/oauth2/refresh_token"
    USER_URL = "https://api.weixin.qq.com/sns/userinfo"
    CHECK_TOKEN_URL = "https://api.weixin.qq.com/sns/auth"

    def get_auth_url(self, state: Optional[str] = None, **kwargs) -> str:
        """获取微信授权 URL

        Args:
            state: 状态参数，用于防止 CSRF 攻击
            **kwargs: 其他参数

        Returns:
            微信授权 URL
        """
        params = self._build_auth_params(state=state, **kwargs)

        # 微信特定参数
        params["appid"] = params.pop("client_id")  # 微信使用 appid 而不是 client_id

        return self._build_url(self.AUTH_URL, params)

    def exchange_code(self, code: str, state: Optional[str] = None) -> TokenInfo:
        """使用授权码换取微信访问令牌

        Args:
            code: 微信授权码
            state: 状态参数

        Returns:
            微信令牌信息

        Raises:
            AuthError: 授权失败
        """
        params = {
            "appid": self.config.client_id,
            "secret": self.config.client_secret,
            "code": code,
            "grant_type": "authorization_code",
        }

        try:
            token_data = self._make_request("GET", self.TOKEN_URL, params=params)

            # 检查错误
            if "errcode" in token_data and token_data["errcode"] != 0:
                self._handle_wechat_error(token_data, "Token exchange")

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
        """获取微信用户信息

        Args:
            token: 微信访问令牌

        Returns:
            标准化的用户信息

        Raises:
            AuthError: 获取用户信息失败
        """
        try:
            # 从 raw_data 中获取 openid
            openid = token.raw_data.get("openid")
            if not openid:
                raise AuthError("Missing openid in token", error_code="MISSING_OPENID")

            params = {
                "access_token": token.access_token,
                "openid": openid,
                "lang": "zh_CN",
            }

            user_data = self._make_request("GET", self.USER_URL, params=params)

            # 检查错误
            if "errcode" in user_data and user_data["errcode"] != 0:
                self._handle_wechat_error(user_data, "Get user info")

            # 解析用户信息
            return self._parse_user_response(user_data)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to get user info: {str(e)}",
                error_code="USER_INFO_FAILED",
                original_error=e,
            )

    def refresh_token(self, refresh_token: str) -> TokenInfo:
        """刷新微信访问令牌

        Args:
            refresh_token: 刷新令牌

        Returns:
            新的令牌信息

        Raises:
            AuthError: 刷新令牌失败
        """
        params = {
            "appid": self.config.client_id,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }

        try:
            token_data = self._make_request(
                "GET", self.REFRESH_TOKEN_URL, params=params
            )

            # 检查错误
            if "errcode" in token_data and token_data["errcode"] != 0:
                self._handle_wechat_error(token_data, "Token refresh")

            # 解析令牌信息
            return self._parse_token_response(token_data)

        except NetworkError:
            raise
        except Exception as e:
            raise AuthError(
                f"Failed to refresh token: {str(e)}",
                error_code="TOKEN_REFRESH_FAILED",
                original_error=e,
            )

    def validate_token(self, token: TokenInfo) -> bool:
        """验证微信令牌有效性

        Args:
            token: 访问令牌

        Returns:
            令牌是否有效
        """
        try:
            # 从 raw_data 中获取 openid
            openid = token.raw_data.get("openid")
            if not openid:
                return False

            params = {"access_token": token.access_token, "openid": openid}

            result = self._make_request("GET", self.CHECK_TOKEN_URL, params=params)

            # 检查结果
            return result.get("errcode") == 0

        except Exception:
            return False

    def _parse_token_response(self, token_data: Dict[str, Any]) -> TokenInfo:
        """解析令牌响应

        Args:
            token_data: 微信令牌响应数据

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

        expires_in = token_data.get("expires_in")
        if expires_in:
            expires_in = int(expires_in)

        return TokenInfo(
            access_token=access_token,
            token_type="Bearer",
            refresh_token=token_data.get("refresh_token"),
            expires_in=expires_in,
            scope=token_data.get("scope"),
            provider=self.name,
            raw_data=token_data,
        )

    def _parse_user_response(self, user_data: Dict[str, Any]) -> UserInfo:
        """解析用户信息响应

        Args:
            user_data: 微信用户响应数据

        Returns:
            标准化的用户信息
        """
        # 解析性别
        gender = Gender.UNKNOWN
        sex = user_data.get("sex")
        if sex == 1:
            gender = Gender.MALE
        elif sex == 2:
            gender = Gender.FEMALE

        # 处理头像 URL（选择最高清的）
        avatar_url = user_data.get("headimgurl")
        if avatar_url:
            # 微信头像 URL 默认是 132x132，可以修改为更高清的
            avatar_url = avatar_url.replace("/132", "/0")

        # 处理地理位置
        location_parts = []
        if user_data.get("country"):
            location_parts.append(user_data["country"])
        if user_data.get("province"):
            location_parts.append(user_data["province"])
        if user_data.get("city"):
            location_parts.append(user_data["city"])

        location = " ".join(location_parts) if location_parts else None

        return UserInfo(
            id=user_data["openid"],
            username=user_data.get("openid"),  # 微信没有用户名概念，使用 openid
            nickname=user_data.get("nickname"),
            email=None,  # 微信不提供邮箱信息
            avatar_url=avatar_url,
            gender=gender,
            location=location,
            bio=None,  # 微信不提供个人简介
            website=None,  # 微信不提供个人网站
            provider=self.name,
            provider_user_id=user_data["openid"],
            raw_data=user_data,
            created_at=None,  # 微信不提供账户创建时间
            updated_at=None,  # 微信不提供更新时间
        )

    def _handle_wechat_error(
        self, response_data: Dict[str, Any], context: str = "API request"
    ) -> None:
        """处理微信错误响应

        Args:
            response_data: 响应数据
            context: 错误上下文

        Raises:
            AuthError: 认证错误
        """
        errcode = response_data.get("errcode", "unknown_error")
        errmsg = response_data.get("errmsg", "Unknown error")

        # 微信错误码映射
        error_messages = {
            40001: "Invalid credential",
            40002: "Invalid grant_type",
            40003: "Invalid openid",
            40004: "Invalid media type",
            40005: "Invalid file type",
            40006: "Invalid file size",
            40007: "Invalid media_id",
            40008: "Invalid message type",
            40009: "Invalid image size",
            40010: "Invalid voice size",
            40011: "Invalid video size",
            40012: "Invalid thumb size",
            40013: "Invalid appid",
            40014: "Invalid access_token",
            40015: "Invalid menu type",
            40016: "Invalid button size",
            40017: "Invalid button type",
            40018: "Invalid button name size",
            40019: "Invalid button key size",
            40020: "Invalid button url size",
            40021: "Invalid menu version",
            40022: "Invalid sub menu level",
            40023: "Invalid sub menu button size",
            40024: "Invalid sub menu button type",
            40025: "Invalid sub menu button name size",
            40026: "Invalid sub menu button key size",
            40027: "Invalid sub menu button url size",
            40028: "Invalid custom menu user",
            40029: "Invalid oauth_code",
            40030: "Invalid refresh_token",
            40031: "Invalid openid list",
            40032: "Invalid openid list size",
            40033: "Invalid request format",
            40035: "Invalid parameter",
            40038: "Invalid request format",
            40039: "Invalid url size",
            40050: "Invalid group id",
            40051: "Invalid group name size",
            41001: "Missing access_token",
            41002: "Missing appid",
            41003: "Missing refresh_token",
            41004: "Missing secret",
            41005: "Missing multimedia file data",
            41006: "Missing media_id",
            41007: "Missing sub_menu data",
            41008: "Missing oauth code",
            41009: "Missing openid",
            42001: "Access_token timeout",
            42002: "Refresh_token timeout",
            42003: "OAuth_code timeout",
            43001: "Need GET request",
            43002: "Need POST request",
            43003: "Need HTTPS request",
            43004: "Need recipient attention",
            43005: "Need friend relationship",
            44001: "Empty multimedia file",
            44002: "Empty POST data",
            44003: "Empty news data",
            44004: "Empty content",
            45001: "Multimedia file size out of limit",
            45002: "Message content out of limit",
            45003: "Title out of limit",
            45004: "Description out of limit",
            45005: "Link out of limit",
            45006: "Picture link out of limit",
            45007: "Voice play time out of limit",
            45008: "News message out of limit",
            45009: "Interface call out of limit",
            46001: "Media data missing",
            46002: "Menu version out of limit",
            46003: "Menu data out of limit",
            47001: "Parse JSON/XML content error",
            48001: "Unauthorized API function",
            50001: "User unauthorized",
            50002: "User limited",
        }

        error_message = error_messages.get(errcode, errmsg)

        raise AuthError(
            f"{context} failed: {error_message}",
            error_code=str(errcode),
            details=response_data,
        )
