"""硅基流动 Qwen 服务，统一管理请求预算与 429 重试。"""

import json
import os
import re
import threading
import time
from collections import deque
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Iterator

from hello_agents import HelloAgentsLLM
from ..config import PROJECT_ROOT  # 确保先加载项目的两个 .env

MAX_RATE_LIMIT_RETRIES = 6
_llm_instance = None
_instance_lock = threading.Lock()


class SlidingWindowRateLimiter:
    """单进程共享的 60 秒滑动窗口；失败请求也保留预算。"""

    def __init__(self, rpm=1000, tpm=50000):
        if rpm <= 0 or tpm <= 0:
            raise ValueError("LLM_RPM 和 LLM_TPM 必须大于 0")
        self.rpm, self.tpm = rpm, tpm
        self._requests = deque()
        self._tokens = 0
        self._lock = threading.Lock()

    def acquire(self, tokens):
        if tokens > self.tpm:
            raise ValueError(f"单次请求预留 {tokens} tokens 超过 TPM {self.tpm}，请缩短输入或降低 max_tokens")
        while True:
            with self._lock:
                now = time.monotonic()
                while self._requests and now - self._requests[0][0] >= 60:
                    _, expired = self._requests.popleft()
                    self._tokens -= expired
                if len(self._requests) < self.rpm and self._tokens + tokens <= self.tpm:
                    self._requests.append((now, tokens))
                    self._tokens += tokens
                    return
                wait = max(0.01, 60 - (now - self._requests[0][0]))
            time.sleep(wait)


class RateLimitRetryLLM:
    """所有 Agent 和调用入口共用 RPM/TPM 预算，不发送 Kimi 专用参数。"""

    def __init__(self, llm, rpm=1000, tpm=50000):
        self._llm = llm
        self._limiter = SlidingWindowRateLimiter(rpm, tpm)

    def _get_retry_wait(self, error, attempt=0):
        current = error
        seen = set()
        while current is not None and id(current) not in seen:
            seen.add(id(current))
            response = getattr(current, "response", None)
            headers = getattr(response, "headers", {})
            retry_after = headers.get("retry-after")
            if retry_after is not None:
                try:
                    return max(0, float(retry_after))
                except ValueError:
                    try:
                        return max(0, (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds())
                    except (ValueError, TypeError):
                        pass
            current = current.__cause__ or current.__context__
        match = re.search(r"try again after\s+(\d+(?:\.\d+)?)", str(error), re.I)
        return float(match.group(1)) + 1 if match else min(60, 2 ** attempt)

    @staticmethod
    def _is_rate_limit(error):
        return ("429" in str(error) or "rate_limit" in str(error).lower()
                or "ratelimit" in type(error).__name__.lower())

    def _prepare(self, messages, kwargs):
        kwargs = dict(kwargs)
        max_tokens = kwargs.setdefault("max_tokens", self._llm.max_tokens)
        if not isinstance(max_tokens, int) or max_tokens <= 0:
            raise ValueError("max_tokens 必须为正整数")
        # UTF-8 字节数保守估算输入（含工具定义），加上完整输出预算。
        # 不返还未用预算，避免并发请求和服务端计量差异导致超限。
        payload = {"messages": messages, **kwargs}
        input_budget = len(json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")) + 32
        return kwargs, input_budget + max_tokens

    def invoke(self, messages, **kwargs):
        kwargs, tokens = self._prepare(messages, kwargs)
        for attempt in range(MAX_RATE_LIMIT_RETRIES):
            self._limiter.acquire(tokens)
            try:
                return self._llm.invoke(messages, **kwargs)
            except Exception as error:
                if not self._is_rate_limit(error) or attempt == MAX_RATE_LIMIT_RETRIES - 1:
                    raise
                time.sleep(self._get_retry_wait(error, attempt))

    def stream_invoke(self, messages, **kwargs) -> Iterator[str]:
        kwargs, tokens = self._prepare(messages, kwargs)
        temperature = kwargs.pop("temperature", self._llm.temperature)
        for attempt in range(MAX_RATE_LIMIT_RETRIES):
            self._limiter.acquire(tokens)
            emitted = False
            response = None
            try:
                response = self._llm._client.chat.completions.create(
                    model=self._llm.model, messages=messages, stream=True,
                    temperature=temperature, **kwargs
                )
                for chunk in response:
                    content = chunk.choices[0].delta.content if chunk.choices else None
                    if content:
                        emitted = True
                        yield content
                return
            except Exception as error:
                # 已输出内容后禁止重播，避免重复拼接结果。
                if emitted or not self._is_rate_limit(error) or attempt == MAX_RATE_LIMIT_RETRIES - 1:
                    raise
                time.sleep(self._get_retry_wait(error, attempt))
            finally:
                if response is not None:
                    response.close()

    def think(self, messages, temperature=None, **kwargs) -> Iterator[str]:
        if temperature is not None:
            kwargs["temperature"] = temperature
        yield from self.stream_invoke(messages, **kwargs)

    def __getattr__(self, name):
        return getattr(self._llm, name)


def get_llm() -> RateLimitRetryLLM:
    """获取进程内共享的 Qwen 客户端和限流器。"""
    global _llm_instance
    with _instance_lock:
        if _llm_instance is None:
            llm = HelloAgentsLLM(
                model=os.getenv("MODEL_NAME") or os.getenv("LLM_MODEL_ID", "Qwen/Qwen2.5-7B-Instruct"),
                api_key=os.getenv("SILICONFLOW_API_KEY") or os.getenv("LLM_API_KEY"),
                base_url=os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1"),
                provider="custom",
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                max_tokens=int(os.getenv("LLM_MAX_TOKENS", "8192")),
                timeout=int(os.getenv("LLM_TIMEOUT", "300")),
            )
            # SDK 内部重试会绕过预算，统一由外层处理。
            llm._client.max_retries = 0
            _llm_instance = RateLimitRetryLLM(
                llm, rpm=int(os.getenv("LLM_RPM", "1000")),
                tpm=int(os.getenv("LLM_TPM", "50000")),
            )
            print(f"✅ LLM: {llm.model} ({llm.base_url}), RPM={_llm_instance._limiter.rpm}, TPM={_llm_instance._limiter.tpm}")
        return _llm_instance


def reset_llm():
    """重置客户端及窗口（仅用于测试或停止请求后的重新配置）。"""
    global _llm_instance
    with _instance_lock:
        _llm_instance = None
