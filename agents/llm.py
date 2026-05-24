"""LLM 客户端封装 - 支持 OpenAI 兼容 API"""
from typing import Optional
from openai import OpenAI
from config import get_llm_config

_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _client
    cfg = get_llm_config()
    if _client is None:
        _client = OpenAI(api_key=cfg.api_key, base_url=cfg.base_url)
    return _client


def reset_client():
    global _client
    _client = None


def list_available_models(api_key: str = None, base_url: str = None) -> list[str]:
    """调用 models.list() 获取可用模型列表"""
    cfg = get_llm_config()
    key = api_key or cfg.api_key
    url = base_url or cfg.base_url
    client = OpenAI(api_key=key, base_url=url)
    models = client.models.list()
    return [m.id for m in models]


def chat(messages: list[dict], system_prompt: str = "") -> str:
    """调用 LLM Chat API，返回回复文本"""
    cfg = get_llm_config()
    if not cfg.api_key:
        raise ValueError("API Key 未配置")

    client = _get_client()
    full_messages = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    resp = client.chat.completions.create(
        model=cfg.model,
        messages=full_messages,
        temperature=cfg.temperature,
        max_tokens=cfg.max_tokens,
    )
    return resp.choices[0].message.content or ""
