"""全局配置管理 - 大模型连接配置"""
from pydantic import BaseModel


class LLMConfig(BaseModel):
    """大模型 API 配置"""
    api_key: str = "sk-dd81b766943b413faca1a65d674f799f"
    base_url: str = "https://api.deepseek.com/v1"
    model: str = "deepseek-v4-flash"
    temperature: float = 0.3
    max_tokens: int = 8192


# 全局单例（运行时通过 API 修改）
_llm_config = LLMConfig()


def get_llm_config() -> LLMConfig:
    return _llm_config


def update_llm_config(**kwargs):
    for k, v in kwargs.items():
        if hasattr(_llm_config, k) and v is not None:
            setattr(_llm_config, k, v)
    return _llm_config


def is_configured() -> bool:
    return bool(_llm_config.api_key)
