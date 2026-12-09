"""Qwen 配置、限流与重试测试，不访问网络。"""

import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.services import llm_service as service


class LimiterTests(unittest.TestCase):
    def check_window(self, rpm, tpm, tokens):
        clock = [0.0]
        def sleep(seconds):
            clock[0] += seconds
        limiter = service.SlidingWindowRateLimiter(rpm, tpm)
        with patch.object(service.time, "monotonic", side_effect=lambda: clock[0]), \
                patch.object(service.time, "sleep", side_effect=sleep) as wait:
            limiter.acquire(tokens)
            limiter.acquire(tokens)
            wait.assert_called_once_with(60.0)
            self.assertEqual(limiter._tokens, tokens)

    def test_rpm_window(self):
        self.check_window(1, 50000, 1)

    def test_tpm_window(self):
        self.check_window(1000, 100, 60)

    def test_oversized_request_fails_without_waiting(self):
        with self.assertRaises(ValueError):
            service.SlidingWindowRateLimiter(1000, 100).acquire(101)

    def test_concurrent_reservations_are_preserved(self):
        limiter = service.SlidingWindowRateLimiter(1000, 50000)
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(limiter.acquire, [100] * 100))
        self.assertEqual(len(limiter._requests), 100)
        self.assertEqual(limiter._tokens, 10000)


class LLMTests(unittest.TestCase):
    def setUp(self):
        self.llm = Mock(max_tokens=8192, temperature=0.7, model="Qwen/Qwen2.5-7B-Instruct")
        self.wrapper = service.RateLimitRetryLLM(self.llm)
        self.wrapper._limiter = Mock()

    def test_retry_reserves_each_attempt_and_omits_kimi_parameters(self):
        self.llm.invoke.side_effect = [RuntimeError("429 try again after 2"), "成功"]
        with patch.object(service.time, "sleep") as sleep:
            self.assertEqual(self.wrapper.invoke([{"role": "user", "content": "北京"}]), "成功")
        sleep.assert_called_once_with(3)
        self.assertEqual(self.wrapper._limiter.acquire.call_count, 2)
        self.assertGreater(self.wrapper._limiter.acquire.call_args.args[0], 8192)
        self.assertNotIn("extra_body", self.llm.invoke.call_args.kwargs)

    def test_non_rate_error_is_not_retried(self):
        self.llm.invoke.side_effect = RuntimeError("401 authentication failed")
        with self.assertRaisesRegex(RuntimeError, "401"):
            self.wrapper.invoke([])
        self.llm.invoke.assert_called_once()

    def test_exhaustion_does_not_sleep_after_last_attempt(self):
        self.llm.invoke.side_effect = RuntimeError("429")
        with patch.object(service.time, "sleep") as sleep, self.assertRaises(RuntimeError):
            self.wrapper.invoke([])
        self.assertEqual(sleep.call_count, service.MAX_RATE_LIMIT_RETRIES - 1)

    def test_wrapped_retry_after_header(self):
        original = RuntimeError("429")
        original.response = SimpleNamespace(headers={"retry-after": "1.5"})
        wrapped = RuntimeError("LLM调用失败: 429")
        wrapped.__context__ = original
        self.assertEqual(self.wrapper._get_retry_wait(wrapped), 1.5)

    def test_stream_retries_before_output_and_keeps_options(self):
        response = Mock()
        response.__iter__ = Mock(return_value=iter([
            SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="完成"))])
        ]))
        create = self.llm._client.chat.completions.create
        create.side_effect = [RuntimeError("429"), response]
        with patch.object(service.time, "sleep"):
            self.assertEqual(list(self.wrapper.think([], temperature=0.2, max_tokens=20)), ["完成"])
        self.assertEqual(self.wrapper._limiter.acquire.call_count, 2)
        for call in create.call_args_list:
            self.assertEqual(call.kwargs["temperature"], 0.2)
            self.assertEqual(call.kwargs["max_tokens"], 20)
        response.close.assert_called_once()

    def test_stream_never_replays_partial_output(self):
        def chunks():
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="开始"))])
            raise RuntimeError("429")
        response = Mock()
        response.__iter__ = Mock(side_effect=chunks)
        create = self.llm._client.chat.completions.create
        create.return_value = response
        stream = self.wrapper.stream_invoke([])
        self.assertEqual(next(stream), "开始")
        with self.assertRaises(RuntimeError):
            next(stream)
        create.assert_called_once()
        response.close.assert_called_once()

    def test_qwen_credentials_and_singleton(self):
        service.reset_llm()
        env = {"MODEL_NAME": "Qwen/Qwen2.5-7B-Instruct", "SILICONFLOW_API_KEY": "test-key",
               "LLM_API_KEY": "legacy-key", "LLM_MODEL_ID": "legacy-model"}
        with patch.dict(os.environ, env, clear=True), patch.object(service, "HelloAgentsLLM") as factory:
            wrapper = service.get_llm()
            self.assertIs(service.get_llm(), wrapper)
            self.assertEqual(factory.call_args.kwargs["api_key"], "test-key")
            self.assertEqual(factory.call_args.kwargs["base_url"], "https://api.siliconflow.cn/v1")
            self.assertEqual(factory.call_args.kwargs["model"], env["MODEL_NAME"])
            self.assertEqual(factory.call_args.kwargs["max_tokens"], 8192)
            self.assertEqual(wrapper._limiter.rpm, 1000)
            self.assertEqual(wrapper._limiter.tpm, 50000)
            self.assertEqual(factory.return_value._client.max_retries, 0)
        service.reset_llm()


if __name__ == "__main__":
    unittest.main()
