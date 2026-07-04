"""
LLM 初始化模块 — 统一从集中配置读取，避免散落 os.getenv
"""
from langchain.chat_models import init_chat_model
from app.core.config import config

model = init_chat_model(
    model=config.llm.model,
    model_provider="openai",
    base_url=config.llm.base_url,
    api_key=config.llm.api_key,
)
