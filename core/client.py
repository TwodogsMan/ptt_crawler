# -*- coding: utf-8 -*-
# @Desc: HTTP 客户端封装

from typing import Optional
import httpx
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from ..config.settings import settings
from ..exceptions.crawler_exceptions import RequestException, TimeoutException


class CrawlerClient:
    """
    封装的 HTTP 客户端

    特性:
    - 统一的请求头配置
    - 自动重试机制
    - 优雅的错误处理
    - 资源自动管理
    """
    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "zh-CN,zh;q=0.9"
    }

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def start(self):
        """启动客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=settings.request_timeout,
                headers=self.DEFAULT_HEADERS,
                follow_redirects=True
            )
            logger.debug("HTTP 客户端已启动")

    async def close(self):
        """关闭客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None
            logger.debug("HTTP 客户端已关闭")

    # get 方法内部会把 httpx 的异常转成自定义异常，
    # 所以 tenacity 要按自定义异常来判断是否重试
    @retry(
        stop=stop_after_attempt(settings.max_retries),
        wait=wait_exponential(multiplier=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        reraise=True,
    )
    async def get(self, url: str, **kwargs) -> httpx.Response:
        """
        发送 GET 请求（带重试）
        :param url: 请求 URL
        :param kwargs: 传递给 httpx 的其他参数
        :return: 响应对象
        """
        if not self._client:
            await self.start()

        logger.debug(f"GET 请求: {url}")

        try:
            response = await self._client.get(url, **kwargs)
            response.raise_for_status()
            logger.info(f"请求成功: {url} [{response.status_code}]")
            return response

        except httpx.TimeoutException as e:
            logger.warning(f"请求超时: {url}")
            raise TimeoutException(f"请求超时: {url}") from e

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP 错误: {url} [{e.response.status_code}]")
            raise RequestException(
                f"HTTP 状态码异常: {e.response.status_code}",
                url=url,
            ) from e

        except Exception as e:
            logger.exception(f"请求异常: {url}")
            raise RequestException(f"请求异常: {e}", url=url) from e