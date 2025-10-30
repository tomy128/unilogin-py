"""
数据模型定义

定义统一的用户信息和令牌信息数据模型，确保不同平台返回的数据格式一致。
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, validator


class Gender(str, Enum):
    """性别枚举"""

    MALE = "male"
    FEMALE = "female"
    UNKNOWN = "unknown"


class UserInfo(BaseModel):
    """统一用户信息模型

    将不同平台的用户信息标准化为统一格式。
    """

    # 基础信息
    id: str = Field(..., description="用户在第三方平台的唯一标识")
    nickname: str = Field(..., description="昵称/显示名称")
    email: Optional[str] = Field(None, description="邮箱地址")

    # 个人信息
    avatar_url: Optional[str] = Field(None, description="头像URL")
    gender: Gender = Field(Gender.UNKNOWN, description="性别")

    # 扩展信息
    raw_data: Dict[str, Any] = Field(..., description="原始数据")

    @validator("email")
    def validate_email(cls, v):
        """验证邮箱格式"""
        if v and "@" not in v:
            raise ValueError("Invalid email format")
        return v

    @validator("avatar_url")
    def validate_url(cls, v):
        """验证URL格式"""
        if v and not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("Invalid URL format")
        return v

    class Config:
        """Pydantic配置"""

        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}


class TokenInfo(BaseModel):
    """统一令牌信息模型

    标准化不同平台的访问令牌信息。
    """

    # 令牌信息
    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="Bearer", description="令牌类型")
    refresh_token: Optional[str] = Field(None, description="刷新令牌")

    # 时间信息
    expires_in: Optional[int] = Field(None, description="过期时间（秒）")
    expires_at: Optional[datetime] = Field(None, description="过期时间点")

    # 权限信息
    scope: Optional[str] = Field(None, description="权限范围")

    # 扩展信息
    raw_data: Dict[str, Any] = Field(default_factory=dict, description="原始令牌数据")

    @validator("expires_at", pre=True, always=True)
    def set_expires_at(cls, v, values):
        """根据expires_in自动计算expires_at"""
        if v is None and "expires_in" in values and values["expires_in"]:
            from datetime import datetime, timedelta

            return datetime.now(timezone.utc) + timedelta(seconds=values["expires_in"])
        return v

    def is_expired(self) -> bool:
        """检查令牌是否已过期"""
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at

    def remaining_time(self):
        """获取令牌剩余有效时间"""
        if self.expires_at is None:
            return None

        remaining = self.expires_at - datetime.now(timezone.utc)
        return remaining

    class Config:
        """Pydantic配置"""

        json_encoders = {datetime: lambda v: v.isoformat() if v else None}


class ProviderConfig(BaseModel):
    """Provider配置模型"""

    client_id: str = Field(..., description="客户端ID")
    client_secret: str = Field(..., description="客户端密钥")
    redirect_uri: Optional[str] = Field(None, description="回调地址")
    scope: Optional[str] = Field(None, description="权限范围")

    # 可选配置
    timeout: int = Field(default=30, description="请求超时时间（秒）")
    max_retries: int = Field(default=3, description="最大重试次数")

    # 扩展配置
    extra_params: Dict[str, Any] = Field(default_factory=dict, description="额外参数")

    @validator("redirect_uri")
    def validate_redirect_uri(cls, v):
        """验证重定向URI格式"""
        if v and not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("Invalid redirect URI format")
        return v

    class Config:
        """Pydantic配置"""

        validate_assignment = True
