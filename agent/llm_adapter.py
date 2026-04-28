from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = httpx.Timeout(120.0)

@dataclass
class Message:
    role: str
    content: str
    tool_calls: list[dict] | None = None
    tool_call_id: str | None = None
    name: str | None = None

@dataclass
class LLMResponse:
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    raw: Any = None

class BaseLLM(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        ...

    @abstractmethod
    async def chat_stream(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        ...

    @abstractmethod
    async def count_tokens(self, text: str) -> int:
        ...

class OpenAILLM(BaseLLM):
    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.3, max_tokens: int = 16384):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)

    def _build_payload(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        stream: bool = False,
        extra_body: dict | None = None,
    ) -> dict:
        msg_list = []
        for m in messages:
            d: dict[str, Any] = {"role": m.role}
            if m.content:
                d["content"] = m.content
            if m.tool_calls:
                d["tool_calls"] = m.tool_calls
            if m.tool_call_id:
                d["tool_call_id"] = m.tool_call_id
            if m.name:
                d["name"] = m.name
            msg_list.append(d)

        final_max_tokens = max_tokens or self.max_tokens
        if "deepseek" in self.model.lower():
            final_max_tokens = min(final_max_tokens, 8192)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": msg_list,
            "temperature": temperature or self.temperature,
            "max_tokens": final_max_tokens,
            "stream": stream,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if extra_body:
            payload.update(extra_body)
        return payload

    async def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        extra_body = None
        if "minimax" in self.model.lower() or "MiniMax" in self.model:
            extra_body = {"reasoning_split": True}

        if "kimi" in self.model.lower():
            temperature = 1.0
        elif temperature is None:
            temperature = self.temperature

        payload = self._build_payload(messages, tools, temperature, max_tokens, extra_body=extra_body)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self.base_url}/chat/completions"
        try:
            resp = await self._client.post(url, json=payload, headers=headers)
            if resp.status_code != 200:
                logger.error(f"LLM API Error {resp.status_code}: {resp.text[:500]}")
            resp.raise_for_status()
            data = resp.json()

            choice = data["choices"][0]["message"]
            content = choice.get("content", "") or ""
            tool_calls = choice.get("tool_calls", [])
            usage = data.get("usage", {})

            return LLMResponse(content=content, tool_calls=tool_calls, usage=usage, raw=data)
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            error_text = e.response.text[:300]
            logger.error(f"LLM请求失败: {status_code} - {error_text}")
            if status_code == 402:
                raise RuntimeError(f"API 余额不足 (402 Payment Required)：请检查 API Key 的账户余额，或切换到其他 LLM 提供商。模型: {self.model}") from e
            elif status_code == 401:
                raise RuntimeError(f"API 认证失败 (401 Unauthorized)：请检查 API Key 是否正确。模型: {self.model}") from e
            elif status_code == 429:
                raise RuntimeError(f"API 请求频率超限 (429 Too Many Requests)：请稍后重试，或降低并发量。模型: {self.model}") from e
            elif status_code == 403:
                raise RuntimeError(f"API 访问被拒绝 (403 Forbidden)：请检查 API Key 的权限。模型: {self.model}") from e
            elif status_code >= 500:
                raise RuntimeError(f"API 服务器错误 ({status_code})：服务端暂时不可用，请稍后重试。模型: {self.model}") from e
            else:
                raise RuntimeError(f"API 请求失败 ({status_code}): {error_text}。模型: {self.model}") from e
        except httpx.ConnectError:
            raise RuntimeError(f"无法连接到 API 服务 ({self.base_url})：请检查网络连接和 API 地址是否正确。") from None
        except httpx.TimeoutException:
            raise RuntimeError(f"API 请求超时 ({self.base_url})：服务响应过慢，请检查网络或更换模型。") from None
        except Exception as e:
            logger.error(f"LLM调用异常: {e}", exc_info=True)
            raise

    async def chat_stream(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        extra_body = None
        if "minimax" in self.model.lower() or "MiniMax" in self.model:
            extra_body = {"reasoning_split": True}

        if "kimi" in self.model.lower():
            temperature = 1.0
        elif temperature is None:
            temperature = self.temperature

        payload = self._build_payload(messages, tools, temperature, max_tokens, stream=True, extra_body=extra_body)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self.base_url}/chat/completions"
        async with self._client.stream("POST", url, json=payload, headers=headers) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    chunk = line[6:]
                    if chunk.strip() == "[DONE]":
                        break
                    try:
                        d = json.loads(chunk)
                        delta = d["choices"][0].get("delta", {})
                        if "content" in delta and delta["content"]:
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    async def count_tokens(self, text: str) -> int:
        return len(text) // 4

class OllamaLLM(BaseLLM):
    def __init__(self, base_url: str, model: str, temperature: float = 0.3, num_ctx: int = 32768):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.num_ctx = num_ctx
        self._client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)

    def _build_payload(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        stream: bool = False,
    ) -> dict:
        msg_list = []
        for m in messages:
            d: dict[str, Any] = {"role": m.role}
            if m.content:
                d["content"] = m.content
            if m.tool_call_id:
                d["tool_call_id"] = m.tool_call_id
            if m.name:
                d["name"] = m.name
            msg_list.append(d)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": msg_list,
            "stream": stream,
            "options": {
                "temperature": temperature or self.temperature,
                "num_ctx": self.num_ctx,
            },
        }
        if tools:
            payload["tools"] = tools
        return payload

    async def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        payload = self._build_payload(messages, tools, temperature)
        url = f"{self.base_url}/api/chat"
        try:
            resp = await self._client.post(url, json=payload)
            resp.raise_for_status()
        except httpx.ConnectError:
            raise RuntimeError(f"无法连接到 Ollama 服务 ({self.base_url})：请确保 Ollama 已启动并运行。") from None
        except httpx.TimeoutException:
            raise RuntimeError(f"Ollama 请求超时 ({self.base_url})：模型可能过大或服务负载过高。") from None
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Ollama 请求失败 ({e.response.status_code}): {e.response.text[:200]}") from e

        data = resp.json()

        content = data.get("message", {}).get("content", "") or ""
        tool_calls = data.get("message", {}).get("tool_calls", [])

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage={
                "prompt_tokens": data.get("prompt_eval_count", 0),
                "completion_tokens": data.get("eval_count", 0),
            },
            raw=data,
        )

    async def chat_stream(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        payload = self._build_payload(messages, tools, temperature, stream=True)
        url = f"{self.base_url}/api/chat"
        async with self._client.stream("POST", url, json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                try:
                    d = json.loads(line)
                    chunk = d.get("message", {}).get("content", "")
                    if chunk:
                        yield chunk
                    if d.get("done", False):
                        break
                except json.JSONDecodeError:
                    continue

    async def count_tokens(self, text: str) -> int:
        return len(text) // 4

class LLMAdapter:
    def __init__(self, config: dict):
        self.config = config
        self.provider = config.get("provider", "ollama")
        self._llm: BaseLLM | None = None
        self._build_llm()

    def _build_llm(self):
        if self.provider == "api":
            cfg = self.config["api"]
            self._llm = OpenAILLM(
                base_url=cfg["base_url"],
                api_key=cfg["api_key"],
                model=cfg["model"],
                temperature=cfg.get("temperature", 0.3),
                max_tokens=cfg.get("max_tokens", 16384),
            )
        elif self.provider == "ollama":
            cfg = self.config["ollama"]
            self._llm = OllamaLLM(
                base_url=cfg["base_url"],
                model=cfg["model"],
                temperature=cfg.get("temperature", 0.3),
                num_ctx=cfg.get("num_ctx", 32768),
            )
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def switch_provider(self, provider: str, **kwargs):
        self.provider = provider
        if provider == "api":
            self.config.setdefault("api", {}).update(kwargs)
        elif provider == "ollama":
            self.config.setdefault("ollama", {}).update(kwargs)
        self._build_llm()

    async def chat(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        logger.debug(f"LLM chat: {len(messages)} messages, provider={self.provider}")
        return await self._chat_with_retry(messages, tools, temperature, max_tokens)

    async def _chat_with_retry(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        max_retries: int = 3,
    ) -> LLMResponse:
        import asyncio

        last_error = None
        for attempt in range(max_retries):
            try:
                return await self._llm.chat(messages, tools, temperature, max_tokens)
            except RuntimeError as e:
                last_error = e
                error_msg = str(e)

                non_retryable = ["402", "401", "403"]
                if any(code in error_msg for code in non_retryable):
                    logger.error(f"Non-retryable error: {error_msg[:100]}")
                    raise

                if attempt < max_retries - 1:
                    delay = min(2 ** attempt * 2, 30)
                    logger.warning(f"LLM retryable error (attempt {attempt+1}/{max_retries}), retrying in {delay}s: {error_msg[:100]}")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"LLM failed after {max_retries} retries: {error_msg[:100]}")
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    delay = min(2 ** attempt * 2, 30)
                    logger.warning(f"LLM unexpected error (attempt {attempt+1}/{max_retries}), retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"LLM failed after {max_retries} retries: {e}")

        raise last_error

    async def chat_stream(
        self,
        messages: list[Message],
        tools: list[dict] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        async for chunk in self._llm.chat_stream(messages, tools, temperature, max_tokens):
            yield chunk

    async def count_tokens(self, text: str) -> int:
        return await self._llm.count_tokens(text)

    @property
    def model_name(self) -> str:
        if self.provider == "api":
            return self.config["api"]["model"]
        return self.config["ollama"]["model"]
