"""
HTTP 客户端模块

提供统一的 HTTP 请求封装，包括重试机制、错误处理和日志记录。
"""

import json
from typing import Any, Dict, Optional, Union
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import NetworkError, RateLimitError


class HttpClient:
    """HTTP 客户端

    提供统一的 HTTP 请求接口，包含重试机制和错误处理。
    """

    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 0.3,
        status_forcelist: Optional[list] = None,
        user_agent: str = "unilogin-py/0.1.0",
    ):
        """初始化 HTTP 客户端

        Args:
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            backoff_factor: 重试间隔因子
            status_forcelist: 需要重试的状态码列表
            user_agent: User-Agent 头
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.user_agent = user_agent

        # 创建会话
        self.session = requests.Session()

        # 设置默认头部
        self.session.headers.update(
            {
                "User-Agent": user_agent,
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
        )

        # 配置重试策略
        if status_forcelist is None:
            status_forcelist = [429, 500, 502, 503, 504]

        retry_strategy = Retry(
            total=max_retries,
            status_forcelist=status_forcelist,
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=backoff_factor,
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[Dict[str, Any], str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None,
        **kwargs,
    ) -> requests.Response:
        """发送 HTTP 请求

        Args:
            method: HTTP 方法
            url: 请求 URL
            params: URL 参数
            data: 请求体数据
            json_data: JSON 数据
            headers: 请求头
            timeout: 超时时间
            **kwargs: 其他参数

        Returns:
            响应对象

        Raises:
            NetworkError: 网络请求失败
            RateLimitError: 请求频率限制
        """
        # 合并头部
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)

        # 设置超时
        request_timeout = timeout or self.timeout

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                data=data,
                json=json_data,
                headers=request_headers,
                timeout=request_timeout,
                **kwargs,
            )

            # 检查响应状态
            self._check_response(response)

            return response

        except requests.exceptions.Timeout as e:
            raise NetworkError(
                "Request timeout", error_code="TIMEOUT", original_error=e
            )
        except requests.exceptions.ConnectionError as e:
            raise NetworkError(
                "Connection error", error_code="CONNECTION_ERROR", original_error=e
            )
        except requests.exceptions.RequestException as e:
            raise NetworkError(
                f"Request failed: {str(e)}",
                error_code="REQUEST_ERROR",
                original_error=e,
            )

    def get(
        self, url: str, params: Optional[Dict[str, Any]] = None, **kwargs
    ) -> requests.Response:
        """发送 GET 请求"""
        return self.request("GET", url, params=params, **kwargs)

    def post(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> requests.Response:
        """发送 POST 请求"""
        return self.request("POST", url, data=data, json_data=json_data, **kwargs)

    def put(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> requests.Response:
        """发送 PUT 请求"""
        return self.request("PUT", url, data=data, json_data=json_data, **kwargs)

    def delete(self, url: str, **kwargs) -> requests.Response:
        """发送 DELETE 请求"""
        return self.request("DELETE", url, **kwargs)

    def get_json(
        self, url: str, params: Optional[Dict[str, Any]] = None, **kwargs
    ) -> Dict[str, Any]:
        """发送 GET 请求并返回 JSON 数据

        Args:
            url: 请求 URL
            params: URL 参数
            **kwargs: 其他参数

        Returns:
            JSON 响应数据

        Raises:
            NetworkError: 响应不是有效的 JSON
        """
        response = self.get(url, params=params, **kwargs)
        return self._parse_json(response)

    def post_json(
        self,
        url: str,
        data: Optional[Union[Dict[str, Any], str]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """发送 POST 请求并返回 JSON 数据"""
        response = self.post(url, data=data, json_data=json_data, **kwargs)
        return self._parse_json(response)

    def _check_response(self, response: requests.Response) -> None:
        """检查响应状态

        Args:
            response: 响应对象

        Raises:
            RateLimitError: 请求频率限制
            NetworkError: 其他 HTTP 错误
        """
        if response.status_code == 429:
            # 处理速率限制
            retry_after = response.headers.get("Retry-After")
            retry_after_seconds = None

            if retry_after:
                try:
                    retry_after_seconds = int(retry_after)
                except ValueError:
                    pass

            raise RateLimitError(
                "Rate limit exceeded",
                status_code=response.status_code,
                response_text=response.text,
                retry_after=retry_after_seconds,
            )

        if not response.ok:
            # 处理其他 HTTP 错误
            error_message = f"HTTP {response.status_code}: {response.reason}"

            # 尝试解析错误详情
            try:
                error_data = response.json()
                if isinstance(error_data, dict):
                    error_message = error_data.get("message", error_message)
                    error_message = error_data.get("error_description", error_message)
            except (ValueError, json.JSONDecodeError):
                pass

            raise NetworkError(
                error_message,
                status_code=response.status_code,
                response_text=response.text,
                error_code=f"HTTP_{response.status_code}",
            )

    def _parse_json(self, response: requests.Response) -> Dict[str, Any]:
        """解析 JSON 响应

        Args:
            response: 响应对象

        Returns:
            JSON 数据

        Raises:
            NetworkError: JSON 解析失败
        """
        try:
            return response.json()
        except (ValueError, json.JSONDecodeError) as e:
            raise NetworkError(
                "Invalid JSON response",
                error_code="INVALID_JSON",
                details={"response_text": response.text},
                original_error=e,
            )

    def build_url(
        self, base_url: str, path: str = "", params: Optional[Dict[str, Any]] = None
    ) -> str:
        """构建完整的 URL

        Args:
            base_url: 基础 URL
            path: 路径
            params: URL 参数

        Returns:
            完整的 URL
        """
        url = base_url.rstrip("/")
        if path:
            url += "/" + path.lstrip("/")

        if params:
            # 过滤空值
            filtered_params = {k: v for k, v in params.items() if v is not None}
            if filtered_params:
                url += "?" + urlencode(filtered_params)

        return url

    def close(self) -> None:
        """关闭会话"""
        if self.session:
            self.session.close()

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
